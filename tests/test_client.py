"""Tests for Scroll protocol client implementation."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from amatl.client import (
    CertificateMismatchError,
    RedirectError,
    ScrollClient,
    ScrollClientError,
    ScrollClientProtocol,
    ScrollConnectionError,
    ScrollProtocolError,
    ScrollTimeoutError,
)
from amatl.protocol import ScrollRequest, ScrollResponse, StatusCode

# =============================================================================
# Test Fixtures
# =============================================================================


def make_success_response(
    status: int = 24,
    mime_type: str = "text/scroll",
    author: str = "Test Author",
    publish_date: str = "2024-01-01T00:00:00Z",
    modification_date: str = "2024-01-01T00:00:00Z",
    body: bytes = b"# Test Content",
) -> bytes:
    """Build a complete success response as bytes."""
    header = (
        f"{status} {mime_type}\r\n{author}\r\n{publish_date}\r\n{modification_date}\r\n"
    )
    return header.encode("utf-8") + body


def make_error_response(
    status: int = 51,
    message: str = "Not found",
) -> bytes:
    """Build an error response as bytes."""
    return f"{status} {message}\r\n".encode()


def make_redirect_response(
    url: str,
    permanent: bool = False,
) -> bytes:
    """Build a redirect response as bytes."""
    status = 31 if permanent else 30
    return f"{status} {url}\r\n".encode()


class FakeTransport:
    """Fake asyncio.Transport for testing."""

    def __init__(self) -> None:
        self.written_data = bytearray()
        self.closed = False
        self._extra_info: dict[str, Any] = {}

    def write(self, data: bytes) -> None:
        if self.closed:
            raise RuntimeError("Transport is closed")
        self.written_data.extend(data)

    def close(self) -> None:
        self.closed = True

    def is_closing(self) -> bool:
        return self.closed

    def get_extra_info(self, name: str, default: Any = None) -> Any:
        return self._extra_info.get(name, default)

    def set_extra_info(self, name: str, value: Any) -> None:
        self._extra_info[name] = value


# =============================================================================
# ScrollClientProtocol Tests
# =============================================================================


class TestScrollClientProtocol:
    """Tests for ScrollClientProtocol (asyncio.Protocol implementation)."""

    @pytest.mark.asyncio
    async def test_sends_request_on_connection(self) -> None:
        """Test that request is sent immediately when connection is made."""
        request = ScrollRequest.from_line("scroll://example.com/page en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future, timeout=30.0)

        transport = FakeTransport()
        protocol.connection_made(transport)

        assert transport.written_data == request.to_bytes()

    @pytest.mark.asyncio
    async def test_accumulates_data_in_buffer(self) -> None:
        """Test that received data is accumulated in buffer."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Send data in chunks
        protocol.data_received(b"24 text/")
        protocol.data_received(b"scroll\r\n")

        assert b"24 text/scroll\r\n" in protocol._buffer

    @pytest.mark.asyncio
    async def test_parses_success_response_on_eof(self) -> None:
        """Test that success response is parsed when EOF is received."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Send complete success response
        response_data = make_success_response(body=b"Hello, world!")
        protocol.data_received(response_data)
        protocol.eof_received()

        response = await response_future
        assert response.status == StatusCode.SUCCESS_DEFAULT
        assert response.author == "Test Author"
        assert response.body == b"Hello, world!"

    @pytest.mark.asyncio
    async def test_parses_error_response(self) -> None:
        """Test that error response is parsed correctly."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Send error response
        protocol.data_received(make_error_response(51, "Not found"))
        protocol.eof_received()

        response = await response_future
        assert response.status == StatusCode.NOT_FOUND
        assert response.meta == "Not found"

    @pytest.mark.asyncio
    async def test_parses_redirect_response(self) -> None:
        """Test that redirect response is parsed correctly."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Send redirect response
        protocol.data_received(make_redirect_response("scroll://example.com/new"))
        protocol.eof_received()

        response = await response_future
        assert response.status == StatusCode.REDIRECT_TEMPORARY
        assert response.redirect_url == "scroll://example.com/new"

    @pytest.mark.asyncio
    async def test_handles_connection_lost_with_data(self) -> None:
        """Test that connection_lost parses buffered data."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Send data then close connection
        protocol.data_received(make_success_response())
        protocol.connection_lost(None)

        response = await response_future
        assert response.is_success

    @pytest.mark.asyncio
    async def test_handles_connection_lost_with_error(self) -> None:
        """Test that connection_lost propagates error."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Connection lost with exception
        protocol.connection_lost(ConnectionResetError("Connection reset"))

        with pytest.raises(ScrollProtocolError, match="Connection lost"):
            await response_future

    @pytest.mark.asyncio
    async def test_handles_empty_response(self) -> None:
        """Test that empty response raises error."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Connection closes without data
        protocol.connection_lost(None)

        with pytest.raises(ScrollProtocolError, match="Connection closed"):
            await response_future

    @pytest.mark.asyncio
    async def test_handles_malformed_response(self) -> None:
        """Test that malformed response raises protocol error."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Send invalid response
        protocol.data_received(b"invalid response data")
        protocol.eof_received()

        with pytest.raises(ScrollProtocolError, match="Invalid response"):
            await response_future

    @pytest.mark.asyncio
    async def test_ignores_data_after_future_done(self) -> None:
        """Test that data received after completion is ignored."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Send complete response
        protocol.data_received(make_error_response())
        protocol.eof_received()

        # More data after completion should be ignored
        buffer_before = len(protocol._buffer)
        protocol.data_received(b"more data")
        assert len(protocol._buffer) == buffer_before


class TestScrollClientProtocolTimeout:
    """Tests for ScrollClientProtocol timeout handling."""

    @pytest.mark.asyncio
    async def test_timeout_triggers_exception(self) -> None:
        """Test that timeout triggers ScrollTimeoutError."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future, timeout=0.01)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Wait for timeout
        await asyncio.sleep(0.05)

        with pytest.raises(ScrollTimeoutError) as exc_info:
            await response_future

        assert exc_info.value.timeout == 0.01
        assert exc_info.value.phase == "response"

    @pytest.mark.asyncio
    async def test_timeout_closes_transport(self) -> None:
        """Test that timeout closes the transport."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future, timeout=0.01)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Wait for timeout
        await asyncio.sleep(0.05)

        assert transport.closed

    @pytest.mark.asyncio
    async def test_response_before_timeout(self) -> None:
        """Test that response received before timeout completes normally."""
        request = ScrollRequest.from_line("scroll://example.com/ en")
        response_future: asyncio.Future[ScrollResponse] = asyncio.Future()
        protocol = ScrollClientProtocol(request, response_future, timeout=1.0)

        transport = FakeTransport()
        protocol.connection_made(transport)

        # Send response immediately
        protocol.data_received(make_error_response())
        protocol.eof_received()

        # Should not timeout
        response = await asyncio.wait_for(response_future, timeout=0.1)
        assert response.status == StatusCode.NOT_FOUND


# =============================================================================
# ScrollClient Tests
# =============================================================================


class TestScrollClientInitialization:
    """Tests for ScrollClient initialization."""

    def test_default_languages(self) -> None:
        """Test that default language is 'en'."""
        client = ScrollClient()
        assert len(client.languages) == 1
        assert str(client.languages[0]) == "en"

    def test_custom_languages(self) -> None:
        """Test that custom languages are set correctly."""
        client = ScrollClient(languages=["en-US", "fr", "de"])
        assert len(client.languages) == 3
        assert client.languages[0].language == "en"
        assert client.languages[0].region == "US"
        assert client.languages[1].language == "fr"

    def test_default_timeout(self) -> None:
        """Test that default timeout is set."""
        client = ScrollClient()
        assert client.timeout == 30.0

    def test_custom_timeout(self) -> None:
        """Test that custom timeout is set."""
        client = ScrollClient(timeout=60.0)
        assert client.timeout == 60.0

    def test_default_max_redirects(self) -> None:
        """Test that default max_redirects is 5."""
        client = ScrollClient()
        assert client.max_redirects == 5

    def test_custom_max_redirects(self) -> None:
        """Test that custom max_redirects is set."""
        client = ScrollClient(max_redirects=10)
        assert client.max_redirects == 10

    def test_default_auto_trust(self) -> None:
        """Test that auto_trust defaults to True."""
        client = ScrollClient()
        assert client.auto_trust is True

    def test_custom_auto_trust(self) -> None:
        """Test that auto_trust can be disabled."""
        client = ScrollClient(auto_trust=False)
        assert client.auto_trust is False


class TestScrollClientContextManager:
    """Tests for ScrollClient context manager."""

    @pytest.mark.asyncio
    async def test_async_context_manager(self) -> None:
        """Test that async context manager works."""
        async with ScrollClient() as client:
            assert isinstance(client, ScrollClient)


class TestScrollClientRequest:
    """Tests for ScrollClient request creation."""

    def test_creates_request_with_languages(self) -> None:
        """Test that request includes configured languages."""
        client = ScrollClient(languages=["en-US", "fr"])

        # Access private method to test request creation
        request = ScrollRequest(
            url="scroll://example.com/",
            languages=client._languages,
            is_metadata_request=False,
        )

        assert len(request.languages) == 2
        assert request.languages[0].region == "US"

    def test_creates_metadata_request(self) -> None:
        """Test that metadata request has is_metadata_request=True."""
        client = ScrollClient()

        request = ScrollRequest(
            url="scroll://example.com/",
            languages=client._languages,
            is_metadata_request=True,
        )

        assert request.is_metadata_request is True


# =============================================================================
# Exception Tests
# =============================================================================


class TestScrollClientExceptions:
    """Tests for client exception classes."""

    def test_connection_error_message(self) -> None:
        """Test ScrollConnectionError message format."""
        cause = OSError("Connection refused")
        error = ScrollConnectionError("example.com", 5699, cause)
        assert "example.com:5699" in str(error)
        assert "Connection refused" in str(error)

    def test_timeout_error_message(self) -> None:
        """Test ScrollTimeoutError message format."""
        error = ScrollTimeoutError(30.0, "connect")
        assert "30" in str(error)
        assert "connect" in str(error)

    def test_certificate_mismatch_error_attributes(self) -> None:
        """Test CertificateMismatchError attributes."""
        error = CertificateMismatchError(
            "example.com",
            5699,
            "sha256:old123",
            "sha256:new456",
        )
        assert error.hostname == "example.com"
        assert error.port == 5699
        assert error.expected_fingerprint == "sha256:old123"
        assert error.received_fingerprint == "sha256:new456"

    def test_redirect_error_attributes(self) -> None:
        """Test RedirectError attributes."""
        error = RedirectError(
            "scroll://example.com/loop",
            "Too many redirects",
            5,
        )
        assert error.url == "scroll://example.com/loop"
        assert error.reason == "Too many redirects"
        assert error.redirect_count == 5

    def test_protocol_error_with_raw_data(self) -> None:
        """Test ScrollProtocolError with raw data."""
        error = ScrollProtocolError("Invalid response", raw_data=b"bad data")
        assert error.raw_data == b"bad data"

    def test_exception_hierarchy(self) -> None:
        """Test that all exceptions inherit from ScrollClientError."""
        assert issubclass(ScrollConnectionError, ScrollClientError)
        assert issubclass(ScrollTimeoutError, ScrollClientError)
        assert issubclass(CertificateMismatchError, ScrollClientError)
        assert issubclass(RedirectError, ScrollClientError)
        assert issubclass(ScrollProtocolError, ScrollClientError)


# =============================================================================
# Redirect Handling Tests
# =============================================================================


class TestScrollClientRedirectHandling:
    """Tests for redirect handling logic."""

    @pytest.mark.asyncio
    async def test_redirect_count_limit(self) -> None:
        """Test that redirect count is checked."""
        client = ScrollClient(max_redirects=2)

        # Directly test the _request method with high redirect_count
        with pytest.raises(RedirectError, match="Too many redirects"):
            await client._request(
                "scroll://example.com/",
                is_metadata=False,
                redirect_count=2,
            )

    @pytest.mark.asyncio
    async def test_redirect_loop_detection(self) -> None:
        """Test that redirect loops are detected."""
        client = ScrollClient()

        # Test with already visited URL
        with pytest.raises(RedirectError, match="Redirect loop detected"):
            await client._request(
                "scroll://example.com/loop",
                is_metadata=False,
                redirect_count=0,
                visited_urls={"scroll://example.com/loop"},
            )


class TestScrollClientURLValidation:
    """Tests for URL validation in client."""

    @pytest.mark.asyncio
    async def test_invalid_url_raises(self) -> None:
        """Test that invalid URL raises ValueError."""
        client = ScrollClient()

        with pytest.raises(ValueError, match="scheme"):
            await client.get("http://example.com/")

    @pytest.mark.asyncio
    async def test_empty_url_raises(self) -> None:
        """Test that empty URL raises ValueError."""
        client = ScrollClient()

        with pytest.raises(ValueError, match="empty"):
            await client.get("")
