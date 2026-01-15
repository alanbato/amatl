"""Low-level asyncio.Protocol for Scroll server connections.

This module implements the low-level protocol handler for Scroll
server connections using asyncio.Protocol pattern.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from amatl.protocol import (
    CRLF,
    MAX_REQUEST_SIZE,
    ScrollRequest,
    ScrollResponse,
    StatusCode,
)

if TYPE_CHECKING:
    from asyncio import Transport

    from .config import RequestContext

logger = logging.getLogger(__name__)


# Type alias for request handler callback
RequestHandlerCallback = Callable[
    [ScrollRequest, "RequestContext"], Awaitable[ScrollResponse]
]


class ScrollServerProtocol(asyncio.Protocol):
    """Low-level protocol handler for Scroll server connections.

    This class follows the asyncio.Protocol pattern for fine-grained control
    over the connection lifecycle. Each instance handles exactly one
    request-response cycle.

    Lifecycle:
        1. connection_made() - TLS handshake completes, start timeout
        2. data_received() - Accumulate request bytes until CRLF
        3. Parse request, invoke handler, send response
        4. connection_lost() - Cleanup

    Examples:
        >>> def protocol_factory():
        ...     return ScrollServerProtocol(
        ...         request_handler=my_handler,
        ...         timeout=30.0,
        ...     )
        >>> server = await loop.create_server(protocol_factory, ...)

    Attributes:
        request_handler: Async callback to handle requests.
        timeout: Request timeout in seconds.
        max_request_size: Maximum request line size.
    """

    def __init__(
        self,
        request_handler: RequestHandlerCallback,
        timeout: float = 30.0,
        max_request_size: int = MAX_REQUEST_SIZE,
    ) -> None:
        """Initialize protocol for a connection.

        Args:
            request_handler: Async function (request, context) -> response.
            timeout: Request timeout in seconds.
            max_request_size: Maximum request line size.
        """
        self.request_handler = request_handler
        self.timeout = timeout
        self.max_request_size = max_request_size

        self._transport: Transport | None = None
        self._buffer = bytearray()
        self._timeout_handle: asyncio.TimerHandle | None = None
        self._request_complete = False
        self._client_ip: str = ""
        self._client_port: int = 0

    def connection_made(self, transport: Transport) -> None:  # type: ignore[override]
        """Called when the TLS handshake completes.

        Starts the timeout timer and extracts client info.
        """
        self._transport = transport

        # Extract client info
        peername = transport.get_extra_info("peername")
        if peername:
            self._client_ip = peername[0]
            self._client_port = peername[1]

        # Start timeout timer
        loop = asyncio.get_running_loop()
        self._timeout_handle = loop.call_later(
            self.timeout,
            self._on_timeout,
        )

    def data_received(self, data: bytes) -> None:
        """Called when request data arrives.

        Accumulates data until CRLF is received, then processes request.
        """
        if self._request_complete:
            return

        self._buffer.extend(data)

        # Check for request line too long
        if len(self._buffer) > self.max_request_size:
            self._send_error(59, "Request too long")
            return

        # Look for CRLF to mark end of request line
        crlf_pos = self._buffer.find(CRLF)
        if crlf_pos != -1:
            self._request_complete = True
            request_line = bytes(self._buffer[:crlf_pos])
            self._process_request(request_line)

    def connection_lost(self, exc: Exception | None) -> None:
        """Called when the connection is closed.

        Cancels any pending timeout.
        """
        self._cancel_timeout()

    def _on_timeout(self) -> None:
        """Handle request timeout."""
        if not self._request_complete:
            self._request_complete = True  # Prevent race with data_received
            self._send_error(40, "Request timeout")

    def _cancel_timeout(self) -> None:
        """Cancel the timeout timer if active."""
        if self._timeout_handle:
            self._timeout_handle.cancel()
            self._timeout_handle = None

    def _process_request(self, request_line: bytes) -> None:
        """Parse request and invoke handler.

        Args:
            request_line: Raw request line bytes.
        """
        self._cancel_timeout()

        # Check for UTF-8 BOM (U+FEFF encoded as 0xEF 0xBB 0xBF)
        if request_line.startswith(b"\xef\xbb\xbf"):
            self._send_error(59, "Request must not begin with BOM")
            return

        # Decode request line
        try:
            line = request_line.decode("utf-8")
        except UnicodeDecodeError:
            self._send_error(59, "Invalid UTF-8 in request")
            return

        # Parse request
        try:
            request = ScrollRequest.from_line(line)
        except ValueError as e:
            self._send_error(59, f"Bad request: {e}")
            return

        # Create request context

        context = self._create_context()

        # Schedule handler execution with error handling
        task = asyncio.create_task(self._run_handler(request, context))
        task.add_done_callback(self._handle_task_done)

    def _create_context(self) -> RequestContext:
        """Create request context with connection info.

        Returns:
            RequestContext with client info.
        """
        from .config import RequestContext

        # Try to get client certificate fingerprint
        cert_fingerprint = None
        if self._transport:
            ssl_object = self._transport.get_extra_info("ssl_object")
            if ssl_object:
                try:
                    cert = ssl_object.getpeercert(binary_form=True)
                    if cert:
                        import hashlib

                        fingerprint = hashlib.sha256(cert).hexdigest()
                        cert_fingerprint = f"sha256:{fingerprint}"
                except Exception as e:
                    logger.debug("Could not extract client certificate: %s", e)

        return RequestContext(
            client_ip=self._client_ip,
            client_port=self._client_port,
            client_cert_fingerprint=cert_fingerprint,
        )

    async def _run_handler(
        self, request: ScrollRequest, context: RequestContext
    ) -> None:
        """Run the request handler and send response.

        Args:
            request: Parsed request.
            context: Request context.
        """
        try:
            response = await self.request_handler(request, context)
        except Exception as e:
            logger.exception("Handler error for %s: %s", request.url, e)
            response = ScrollResponse.error(StatusCode(40), "Internal server error")

        self._send_response(response)

    def _handle_task_done(self, task: asyncio.Task) -> None:
        """Handle completion of the handler task.

        Logs any unhandled exceptions from the task.

        Args:
            task: The completed task.
        """
        if task.cancelled():
            logger.debug("Handler task was cancelled")
            return

        exc = task.exception()
        if exc is not None:
            logger.error("Unhandled exception in handler task: %s", exc)

    def _send_response(self, response: ScrollResponse) -> None:
        """Send response and close connection.

        Args:
            response: Response to send.
        """
        if self._transport is None or self._transport.is_closing():
            return

        try:
            self._transport.write(response.to_bytes())
        except Exception as e:
            logger.error("Error sending response: %s", e)
        finally:
            self._transport.close()

    def _send_error(self, status: int, message: str) -> None:
        """Send error response and close connection.

        Args:
            status: Status code.
            message: Error message.
        """
        from amatl.protocol import StatusCode

        # Map status to StatusCode enum
        try:
            status_code = StatusCode(status)
        except ValueError:
            status_code = StatusCode.TEMPORARY_FAILURE

        response = ScrollResponse(status=status_code, meta=message)
        self._send_response(response)
