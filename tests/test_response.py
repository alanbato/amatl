"""Tests for ScrollResponse dataclass."""

import pytest

from amatl.protocol.response import ScrollResponse
from amatl.protocol.status import StatusCode


class TestScrollResponseCreation:
    """Tests for ScrollResponse factory methods."""

    def test_success_factory(self) -> None:
        """Test creating success response."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/scroll",
            author="Alice",
            publish_date="2024-01-01T00:00:00Z",
            modification_date="2024-01-15T12:00:00Z",
            body=b"# Hello",
        )
        assert resp.status == StatusCode.SUCCESS_DEFAULT
        assert resp.meta == "text/scroll"
        assert resp.author == "Alice"
        assert resp.publish_date == "2024-01-01T00:00:00Z"
        assert resp.body == b"# Hello"

    def test_success_factory_invalid_status(self) -> None:
        """Test that success factory rejects non-success status."""
        with pytest.raises(ValueError, match="Invalid success status"):
            ScrollResponse.success(StatusCode.NOT_FOUND, "text/scroll")

    def test_redirect_factory_temporary(self) -> None:
        """Test creating temporary redirect."""
        resp = ScrollResponse.redirect("scroll://example.com/new")
        assert resp.status == StatusCode.REDIRECT_TEMPORARY
        assert resp.meta == "scroll://example.com/new"

    def test_redirect_factory_permanent(self) -> None:
        """Test creating permanent redirect."""
        resp = ScrollResponse.redirect("scroll://example.com/new", permanent=True)
        assert resp.status == StatusCode.REDIRECT_PERMANENT

    def test_error_factory(self) -> None:
        """Test creating error response."""
        resp = ScrollResponse.error(StatusCode.NOT_FOUND, "Page not found")
        assert resp.status == StatusCode.NOT_FOUND
        assert resp.meta == "Page not found"

    def test_error_factory_invalid_status(self) -> None:
        """Test that error factory rejects non-error status."""
        with pytest.raises(ValueError, match="Invalid error status"):
            ScrollResponse.error(StatusCode.SUCCESS_DEFAULT, "error")

    def test_not_found_shorthand(self) -> None:
        """Test not_found convenience method."""
        resp = ScrollResponse.not_found("Resource missing")
        assert resp.status == StatusCode.NOT_FOUND
        assert resp.meta == "Resource missing"

    def test_bad_request_shorthand(self) -> None:
        """Test bad_request convenience method."""
        resp = ScrollResponse.bad_request("Malformed URL")
        assert resp.status == StatusCode.BAD_REQUEST

    def test_input_required_normal(self) -> None:
        """Test creating normal input request."""
        resp = ScrollResponse.input_required("Enter your name:")
        assert resp.status == StatusCode.INPUT
        assert resp.meta == "Enter your name:"

    def test_input_required_sensitive(self) -> None:
        """Test creating sensitive input request."""
        resp = ScrollResponse.input_required("Password:", sensitive=True)
        assert resp.status == StatusCode.SENSITIVE_INPUT


class TestScrollResponseProperties:
    """Tests for ScrollResponse properties."""

    def test_is_success(self) -> None:
        """Test is_success property."""
        resp = ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/scroll")
        assert resp.is_success is True
        assert resp.is_error is False
        assert resp.is_redirect is False

    def test_is_redirect(self) -> None:
        """Test is_redirect property."""
        resp = ScrollResponse.redirect("/new")
        assert resp.is_redirect is True
        assert resp.is_success is False

    def test_is_error(self) -> None:
        """Test is_error property."""
        resp = ScrollResponse.error(StatusCode.NOT_FOUND, "Not found")
        assert resp.is_error is True
        assert resp.is_success is False

    def test_is_input(self) -> None:
        """Test is_input property."""
        resp = ScrollResponse.input_required("Enter name:")
        assert resp.is_input is True
        assert resp.is_success is False

    def test_mime_type_for_success(self) -> None:
        """Test mime_type extracts type from meta."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/scroll; charset=utf-8",
            body=b"test",
        )
        assert resp.mime_type == "text/scroll"

    def test_mime_type_for_non_success(self) -> None:
        """Test mime_type returns None for non-success."""
        resp = ScrollResponse.error(StatusCode.NOT_FOUND, "Not found")
        assert resp.mime_type is None

    def test_charset_default(self) -> None:
        """Test charset defaults to utf-8."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/scroll",
            body=b"test",
        )
        assert resp.charset == "utf-8"

    def test_charset_from_meta(self) -> None:
        """Test charset extracted from MIME type parameters."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/scroll; charset=iso-8859-1",
            body=b"test",
        )
        assert resp.charset == "iso-8859-1"

    def test_redirect_url(self) -> None:
        """Test redirect_url property."""
        resp = ScrollResponse.redirect("scroll://example.com/new")
        assert resp.redirect_url == "scroll://example.com/new"

    def test_redirect_url_for_non_redirect(self) -> None:
        """Test redirect_url returns None for non-redirect."""
        resp = ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/scroll")
        assert resp.redirect_url is None

    def test_language_from_meta(self) -> None:
        """Test language extracted from MIME type parameters."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/scroll; lang=en-US",
            body=b"test",
        )
        assert resp.language == "en-US"

    def test_language_not_present(self) -> None:
        """Test language returns None when not in meta."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/scroll",
            body=b"test",
        )
        assert resp.language is None


class TestScrollResponseSerialization:
    """Tests for ScrollResponse serialization."""

    def test_to_bytes_success(self) -> None:
        """Test serialization of success response."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/scroll",
            author="Alice",
            publish_date="2024-01-01T00:00:00Z",
            modification_date="2024-01-15T12:00:00Z",
            body=b"# Hello",
        )
        data = resp.to_bytes()
        assert data.startswith(b"24 text/scroll\r\n")
        assert b"Alice\r\n" in data
        assert b"2024-01-01T00:00:00Z\r\n" in data
        assert data.endswith(b"# Hello")

    def test_to_bytes_error(self) -> None:
        """Test serialization of error response."""
        resp = ScrollResponse.error(StatusCode.NOT_FOUND, "Page not found")
        assert resp.to_bytes() == b"51 Page not found\r\n"

    def test_to_bytes_redirect(self) -> None:
        """Test serialization of redirect response."""
        resp = ScrollResponse.redirect("/new")
        assert resp.to_bytes() == b"30 /new\r\n"

    def test_from_bytes_error(self) -> None:
        """Test parsing error response from bytes."""
        data = b"51 Not found\r\n"
        resp = ScrollResponse.from_bytes(data)
        assert resp.status == StatusCode.NOT_FOUND
        assert resp.meta == "Not found"

    def test_from_bytes_success(self) -> None:
        """Test parsing success response from bytes."""
        data = b"24 text/scroll\r\nAlice\r\n2024-01-01\r\n2024-01-15\r\n# Hello"
        resp = ScrollResponse.from_bytes(data)
        assert resp.status == StatusCode.SUCCESS_DEFAULT
        assert resp.meta == "text/scroll"
        assert resp.author == "Alice"
        assert resp.publish_date == "2024-01-01"
        assert resp.body == b"# Hello"

    def test_from_bytes_invalid_format(self) -> None:
        """Test parsing invalid response raises error."""
        with pytest.raises(ValueError, match="missing CRLF"):
            ScrollResponse.from_bytes(b"no crlf")

    def test_roundtrip_success(self) -> None:
        """Test success response roundtrip."""
        original = ScrollResponse.success(
            StatusCode.SUCCESS_ARTS,
            "text/scroll",
            author="Bob",
            publish_date="2024-01-01T00:00:00Z",
            modification_date="2024-02-01T00:00:00Z",
            body=b"Content here",
        )
        data = original.to_bytes()
        parsed = ScrollResponse.from_bytes(data)
        assert parsed.status == original.status
        assert parsed.meta == original.meta
        assert parsed.author == original.author
        assert parsed.body == original.body


class TestScrollResponseFrozen:
    """Tests for ScrollResponse immutability."""

    def test_is_frozen(self) -> None:
        """Test that ScrollResponse is immutable."""
        resp = ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/scroll")
        with pytest.raises(AttributeError):
            resp.status = StatusCode.NOT_FOUND  # type: ignore[misc]

    def test_is_hashable(self) -> None:
        """Test that ScrollResponse is hashable."""
        resp = ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/scroll")
        resp_set = {resp}
        assert resp in resp_set
