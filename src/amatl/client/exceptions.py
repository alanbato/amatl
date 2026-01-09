"""Client-specific exceptions for Scroll protocol.

This module defines the exception hierarchy for the Scroll client,
providing clear error messages for different failure modes.
"""

from __future__ import annotations


class ScrollClientError(Exception):
    """Base exception for all Scroll client errors.

    All client-specific exceptions inherit from this class, making it
    easy to catch any client error with a single except clause.

    Examples:
        >>> try:
        ...     response = await client.get(url)
        ... except ScrollClientError as e:
        ...     print(f"Client error: {e}")
    """

    pass


class ScrollConnectionError(ScrollClientError):
    """Failed to establish connection to server.

    Raised when the client cannot connect to the server due to
    network issues, DNS resolution failure, or connection refused.

    Attributes:
        hostname: The hostname we tried to connect to.
        port: The port we tried to connect to.
        cause: The underlying exception that caused the failure.
    """

    def __init__(
        self,
        hostname: str,
        port: int,
        cause: Exception | None = None,
    ) -> None:
        self.hostname = hostname
        self.port = port
        self.cause = cause
        message = f"Failed to connect to {hostname}:{port}"
        if cause:
            message = f"{message}: {cause}"
        super().__init__(message)


class ScrollTimeoutError(ScrollClientError):
    """Request timed out.

    Raised when a request exceeds the configured timeout duration.
    This can happen during connection, sending the request, or
    waiting for the response.

    Attributes:
        timeout: The timeout duration in seconds.
        phase: The phase where timeout occurred (connect/request/response).
    """

    def __init__(self, timeout: float, phase: str = "request") -> None:
        self.timeout = timeout
        self.phase = phase
        super().__init__(f"Request timed out after {timeout}s during {phase}")


class TLSError(ScrollClientError):
    """TLS handshake or certificate error.

    Base class for TLS-related errors. Raised when the TLS handshake
    fails for reasons other than certificate verification.

    Attributes:
        hostname: The hostname we tried to connect to.
        cause: The underlying SSL exception.
    """

    def __init__(
        self,
        hostname: str,
        cause: Exception | None = None,
    ) -> None:
        self.hostname = hostname
        self.cause = cause
        message = f"TLS error connecting to {hostname}"
        if cause:
            message = f"{message}: {cause}"
        super().__init__(message)


class CertificateMismatchError(TLSError):
    """TOFU certificate mismatch detected.

    Raised when a server presents a certificate that does not match
    the previously trusted certificate. This could indicate a
    man-in-the-middle attack or a legitimate certificate change.

    Attributes:
        hostname: The server hostname.
        port: The server port.
        expected_fingerprint: The fingerprint we have stored (trusted).
        received_fingerprint: The fingerprint we received from server.

    Examples:
        >>> try:
        ...     response = await client.get(url)
        ... except CertificateMismatchError as e:
        ...     print(f"Certificate mismatch for {e.hostname}:{e.port}")
        ...     print(f"Expected: {e.expected_fingerprint}")
        ...     print(f"Received: {e.received_fingerprint}")
        ...     # User must decide whether to trust the new certificate
    """

    def __init__(
        self,
        hostname: str,
        port: int,
        expected_fingerprint: str,
        received_fingerprint: str,
    ) -> None:
        self.port = port
        self.expected_fingerprint = expected_fingerprint
        self.received_fingerprint = received_fingerprint
        super().__init__(hostname)
        # Override message
        self.args = (
            f"Certificate mismatch for {hostname}:{port}\n"
            f"Expected: {expected_fingerprint}\n"
            f"Received: {received_fingerprint}\n"
            f"This could indicate a man-in-the-middle attack.",
        )


class RedirectError(ScrollClientError):
    """Redirect error.

    Raised when redirect handling fails due to too many redirects,
    redirect loops, or invalid redirect URLs.

    Attributes:
        url: The URL that triggered the error.
        reason: Description of why the redirect failed.
        redirect_count: Number of redirects followed before error.
    """

    def __init__(
        self,
        url: str,
        reason: str,
        redirect_count: int = 0,
    ) -> None:
        self.url = url
        self.reason = reason
        self.redirect_count = redirect_count
        super().__init__(f"Redirect error for {url}: {reason}")


class ScrollProtocolError(ScrollClientError):
    """Protocol-level error.

    Raised when the server response does not conform to the Scroll
    protocol specification, such as malformed status lines or
    invalid headers.

    Attributes:
        message: Description of the protocol violation.
        raw_data: The raw bytes that caused the error (if available).
    """

    def __init__(
        self,
        message: str,
        raw_data: bytes | None = None,
    ) -> None:
        self.raw_data = raw_data
        super().__init__(message)
