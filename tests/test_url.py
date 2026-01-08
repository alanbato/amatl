"""Tests for URL parsing utilities."""

import pytest

from amatl.utils.url import (
    ParsedURL,
    build_url,
    is_scroll_url,
    normalize_url,
    parse_url,
    validate_url,
)


class TestParseURL:
    """Tests for parse_url function."""

    def test_parse_simple_url(self) -> None:
        """Test parsing simple scroll URL."""
        parsed = parse_url("scroll://example.com/")
        assert parsed.scheme == "scroll"
        assert parsed.hostname == "example.com"
        assert parsed.port == 5699
        assert parsed.path == "/"

    def test_parse_url_with_path(self) -> None:
        """Test parsing URL with path."""
        parsed = parse_url("scroll://example.com/path/to/page")
        assert parsed.path == "/path/to/page"

    def test_parse_url_with_port(self) -> None:
        """Test parsing URL with explicit port."""
        parsed = parse_url("scroll://example.com:8080/page")
        assert parsed.port == 8080

    def test_parse_url_with_query(self) -> None:
        """Test parsing URL with query string."""
        parsed = parse_url("scroll://example.com/search?q=test")
        assert parsed.query == "q=test"
        assert parsed.path == "/search"

    def test_default_path(self) -> None:
        """Test that empty path defaults to /."""
        parsed = parse_url("scroll://example.com")
        assert parsed.path == "/"

    def test_normalized_url(self) -> None:
        """Test normalized URL representation."""
        parsed = parse_url("scroll://example.com:5699/page")
        # Default port should be omitted in normalized form
        assert parsed.normalized == "scroll://example.com/page"

    def test_normalized_with_custom_port(self) -> None:
        """Test normalized URL includes non-default port."""
        parsed = parse_url("scroll://example.com:8080/page")
        assert ":8080" in parsed.normalized

    def test_empty_url_raises(self) -> None:
        """Test that empty URL raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            parse_url("")

    def test_wrong_scheme_raises(self) -> None:
        """Test that non-scroll scheme raises ValueError."""
        with pytest.raises(ValueError, match="Invalid scheme"):
            parse_url("http://example.com/")

        with pytest.raises(ValueError, match="Invalid scheme"):
            parse_url("gemini://example.com/")

    def test_missing_scheme_raises(self) -> None:
        """Test that URL without scheme raises ValueError."""
        with pytest.raises(ValueError, match="missing scheme"):
            parse_url("example.com/page")

    def test_missing_hostname_raises(self) -> None:
        """Test that URL without hostname raises ValueError."""
        with pytest.raises(ValueError, match="must include hostname"):
            parse_url("scroll:///page")

    def test_userinfo_rejected(self) -> None:
        """Test that userinfo in URL is rejected."""
        with pytest.raises(ValueError, match="must not contain userinfo"):
            parse_url("scroll://user:pass@example.com/")

    def test_fragment_rejected(self) -> None:
        """Test that fragment in URL is rejected."""
        with pytest.raises(ValueError, match="must not contain fragment"):
            parse_url("scroll://example.com/#section")


class TestValidateURL:
    """Tests for validate_url function."""

    def test_valid_url(self) -> None:
        """Test validation of valid URL."""
        validate_url("scroll://example.com/")  # Should not raise

    def test_url_too_long(self) -> None:
        """Test that excessively long URL is rejected."""
        long_path = "/" + "a" * 1000
        with pytest.raises(ValueError, match="too long"):
            validate_url(f"scroll://example.com{long_path}")


class TestNormalizeURL:
    """Tests for normalize_url function."""

    def test_normalize_adds_slash(self) -> None:
        """Test that normalize adds trailing slash when needed."""
        assert normalize_url("scroll://example.com") == "scroll://example.com/"

    def test_normalize_removes_default_port(self) -> None:
        """Test that normalize removes default port."""
        result = normalize_url("scroll://example.com:5699/page")
        assert ":5699" not in result

    def test_normalize_preserves_custom_port(self) -> None:
        """Test that normalize preserves non-default port."""
        result = normalize_url("scroll://example.com:8080/page")
        assert ":8080" in result


class TestBuildURL:
    """Tests for build_url function."""

    def test_build_simple_url(self) -> None:
        """Test building simple URL."""
        url = build_url("example.com", "/page")
        assert url == "scroll://example.com/page"

    def test_build_with_port(self) -> None:
        """Test building URL with custom port."""
        url = build_url("example.com", "/page", port=8080)
        assert url == "scroll://example.com:8080/page"

    def test_build_omits_default_port(self) -> None:
        """Test that default port is omitted."""
        url = build_url("example.com", "/page", port=5699)
        assert ":5699" not in url

    def test_build_with_query(self) -> None:
        """Test building URL with query string."""
        url = build_url("example.com", "/search", query="q=test")
        assert url == "scroll://example.com/search?q=test"

    def test_build_adds_leading_slash(self) -> None:
        """Test that leading slash is added to path."""
        url = build_url("example.com", "page")
        assert url == "scroll://example.com/page"

    def test_build_empty_hostname_raises(self) -> None:
        """Test that empty hostname raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            build_url("", "/page")


class TestIsScrollURL:
    """Tests for is_scroll_url function."""

    def test_valid_scroll_url(self) -> None:
        """Test that valid scroll URL returns True."""
        assert is_scroll_url("scroll://example.com/") is True
        assert is_scroll_url("scroll://example.com/page") is True
        assert is_scroll_url("scroll://example.com:8080/") is True

    def test_invalid_url(self) -> None:
        """Test that invalid URL returns False."""
        assert is_scroll_url("http://example.com/") is False
        assert is_scroll_url("not a url") is False
        assert is_scroll_url("") is False


class TestParsedURL:
    """Tests for ParsedURL named tuple."""

    def test_is_named_tuple(self) -> None:
        """Test that ParsedURL is a named tuple."""
        parsed = parse_url("scroll://example.com/")
        assert isinstance(parsed, tuple)
        assert isinstance(parsed, ParsedURL)

    def test_immutable(self) -> None:
        """Test that ParsedURL is immutable."""
        parsed = parse_url("scroll://example.com/")
        with pytest.raises(AttributeError):
            parsed.hostname = "other.com"  # type: ignore[misc]

    def test_hashable(self) -> None:
        """Test that ParsedURL is hashable."""
        parsed = parse_url("scroll://example.com/")
        url_set = {parsed}
        assert parsed in url_set
