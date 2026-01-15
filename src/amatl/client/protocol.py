"""Low-level asyncio.Protocol for Scroll client connections.

This module implements the low-level protocol handler for a single
Scroll request-response cycle using asyncio.Protocol pattern.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from amatl.protocol import ScrollRequest, ScrollResponse

from .exceptions import ScrollProtocolError, ScrollTimeoutError

if TYPE_CHECKING:
    from asyncio import Transport


class ScrollClientProtocol(asyncio.Protocol):
    """Low-level protocol handler for a single Scroll request-response.

    This class follows the asyncio.Protocol pattern for fine-grained control
    over the connection lifecycle. Each instance handles exactly one request
    and should not be reused.

    Lifecycle:
        1. connection_made() - TLS handshake completes, send request
        2. data_received() - Accumulate response bytes (may be called multiple times)
        3. connection_lost() or eof_received() - Parse response and complete future

    Example:
        >>> request = ScrollRequest.from_line("scroll://example.com/ en")
        >>> response_future = asyncio.Future()
        >>> protocol = ScrollClientProtocol(request, response_future)
        >>> # asyncio will call connection_made, data_received, etc.
        >>> response = await response_future

    Attributes:
        request: The ScrollRequest to send.
        response_future: Future that will be resolved with ScrollResponse.
        timeout: Response timeout in seconds.
    """

    def __init__(
        self,
        request: ScrollRequest,
        response_future: asyncio.Future[ScrollResponse],
        timeout: float = 30.0,
    ) -> None:
        """Initialize protocol for a single request.

        Args:
            request: The ScrollRequest to send when connected.
            response_future: Future to resolve with the response.
            timeout: Response timeout in seconds.
        """
        self.request = request
        self.response_future = response_future
        self.timeout = timeout

        self._transport: Transport | None = None
        self._buffer = bytearray()
        self._timeout_handle: asyncio.TimerHandle | None = None

    def connection_made(self, transport: Transport) -> None:  # type: ignore[override]
        """Called when the TLS handshake completes.

        Sends the request immediately and starts the timeout timer.
        """
        self._transport = transport

        # Send request immediately
        request_bytes = self.request.to_bytes()
        transport.write(request_bytes)

        # Start timeout timer
        loop = asyncio.get_running_loop()
        self._timeout_handle = loop.call_later(
            self.timeout,
            self._on_timeout,
        )

    def data_received(self, data: bytes) -> None:
        """Called when response data arrives.

        Accumulates data in the buffer. The response is parsed when
        the connection closes (eof_received or connection_lost).
        """
        if self.response_future.done():
            return
        self._buffer.extend(data)

    def eof_received(self) -> bool | None:
        """Called when the server closes its write side.

        For Scroll protocol, EOF signals end of response body.
        Parse the complete response.

        Returns:
            True to allow half-close (keep reading).
        """
        self._complete_response()
        return True

    def connection_lost(self, exc: Exception | None) -> None:
        """Called when the connection is closed.

        If the response hasn't been completed yet (e.g., due to error),
        propagate the exception or parse what we have.
        """
        self._cancel_timeout()

        if self.response_future.done():
            return

        if exc is not None:
            self.response_future.set_exception(
                ScrollProtocolError(
                    f"Connection lost: {exc}",
                    raw_data=bytes(self._buffer) if self._buffer else None,
                )
            )
        elif self._buffer:
            # Connection closed cleanly but eof_received wasn't called
            self._complete_response()
        else:
            self.response_future.set_exception(
                ScrollProtocolError("Connection closed before response received")
            )

    def _on_timeout(self) -> None:
        """Handle response timeout."""
        if not self.response_future.done():
            self.response_future.set_exception(
                ScrollTimeoutError(self.timeout, "response")
            )
        if self._transport:
            self._transport.close()

    def _cancel_timeout(self) -> None:
        """Cancel the timeout timer if active."""
        if self._timeout_handle:
            self._timeout_handle.cancel()
            self._timeout_handle = None

    def _complete_response(self) -> None:
        """Parse the buffered data and complete the response future."""
        self._cancel_timeout()

        if self.response_future.done():
            return

        if not self._buffer:
            self.response_future.set_exception(
                ScrollProtocolError("Empty response received")
            )
            return

        try:
            response = ScrollResponse.from_bytes(bytes(self._buffer))
            self.response_future.set_result(response)
        except ValueError as e:
            self.response_future.set_exception(
                ScrollProtocolError(
                    f"Invalid response: {e}",
                    raw_data=bytes(self._buffer),
                )
            )
