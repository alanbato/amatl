"""Tests for ScrollRequest dataclass."""

import pytest

from amatl.protocol.request import ScrollRequest


class TestScrollRequestParsing:
    """Tests for ScrollRequest.from_line parsing."""

    def test_parse_simple_request(self) -> None:
        """Test parsing simple request with one language."""
        req = ScrollRequest.from_line("scroll://example.com/ en")
        assert req.url == "scroll://example.com/"
        assert len(req.languages) == 1
        assert req.languages[0].language == "en"
        assert req.is_metadata_request is False

    def test_parse_request_with_path(self) -> None:
        """Test parsing request with URL path."""
        req = ScrollRequest.from_line("scroll://example.com/page en-US")
        assert req.url == "scroll://example.com/page"
        assert req.languages[0].region == "US"

    def test_parse_multiple_languages(self) -> None:
        """Test parsing request with multiple languages."""
        req = ScrollRequest.from_line("scroll://example.com/ en-US,fr,es")
        assert len(req.languages) == 3
        assert req.languages[0].language == "en"
        assert req.languages[1].language == "fr"
        assert req.languages[2].language == "es"

    def test_parse_metadata_request(self) -> None:
        """Test parsing metadata request with + prefix."""
        req = ScrollRequest.from_line("scroll://example.com/page +en")
        assert req.is_metadata_request is True
        assert len(req.languages) == 1
        assert req.languages[0].language == "en"

    def test_parse_metadata_request_multiple_langs(self) -> None:
        """Test parsing metadata request with multiple languages."""
        req = ScrollRequest.from_line("scroll://example.com/ +en-US,fr")
        assert req.is_metadata_request is True
        assert len(req.languages) == 2


class TestScrollRequestValidation:
    """Tests for ScrollRequest validation."""

    def test_empty_line_raises(self) -> None:
        """Test that empty line raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            ScrollRequest.from_line("")

    def test_missing_languages_raises(self) -> None:
        """Test that missing language list raises ValueError."""
        with pytest.raises(ValueError, match="expected 'URL LanguageList'"):
            ScrollRequest.from_line("scroll://example.com/")

    def test_empty_url_raises(self) -> None:
        """Test that empty URL raises ValueError."""
        with pytest.raises(ValueError, match="URL cannot be empty"):
            ScrollRequest.from_line(" en")

    def test_empty_language_after_plus_raises(self) -> None:
        """Test that + without languages raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty after"):
            ScrollRequest.from_line("scroll://example.com/ +")

    def test_invalid_language_raises(self) -> None:
        """Test that invalid language tag raises ValueError."""
        with pytest.raises(ValueError, match="Invalid language list"):
            ScrollRequest.from_line("scroll://example.com/ invalid!")


class TestScrollRequestSerialization:
    """Tests for ScrollRequest.to_bytes serialization."""

    def test_to_bytes_simple(self) -> None:
        """Test serialization of simple request."""
        req = ScrollRequest.from_line("scroll://example.com/ en")
        assert req.to_bytes() == b"scroll://example.com/ en\r\n"

    def test_to_bytes_multiple_languages(self) -> None:
        """Test serialization preserves language order."""
        req = ScrollRequest.from_line("scroll://example.com/ en-US,fr")
        assert req.to_bytes() == b"scroll://example.com/ en-US,fr\r\n"

    def test_to_bytes_metadata_request(self) -> None:
        """Test serialization includes + prefix for metadata."""
        req = ScrollRequest.from_line("scroll://example.com/ +en")
        assert req.to_bytes() == b"scroll://example.com/ +en\r\n"

    def test_roundtrip(self) -> None:
        """Test that parse -> serialize -> parse produces same result."""
        original = "scroll://example.com/page en-US,fr"
        req1 = ScrollRequest.from_line(original)
        serialized = req1.to_bytes()
        req2 = ScrollRequest.from_line(serialized.decode("utf-8").rstrip("\r\n"))
        assert req1.url == req2.url
        assert req1.languages == req2.languages
        assert req1.is_metadata_request == req2.is_metadata_request


class TestScrollRequestProperties:
    """Tests for ScrollRequest properties."""

    def test_primary_language(self) -> None:
        """Test primary_language returns first language."""
        req = ScrollRequest.from_line("scroll://example.com/ en-US,fr")
        assert req.primary_language is not None
        assert req.primary_language.language == "en"
        assert req.primary_language.region == "US"

    def test_str_representation(self) -> None:
        """Test __str__ provides readable representation."""
        req = ScrollRequest.from_line("scroll://example.com/ en")
        assert "scroll://example.com/" in str(req)
        assert "en" in str(req)

    def test_str_metadata_request(self) -> None:
        """Test __str__ includes + for metadata requests."""
        req = ScrollRequest.from_line("scroll://example.com/ +en")
        assert "+" in str(req)


class TestScrollRequestFrozen:
    """Tests for ScrollRequest immutability."""

    def test_is_frozen(self) -> None:
        """Test that ScrollRequest is immutable."""
        req = ScrollRequest.from_line("scroll://example.com/ en")
        with pytest.raises(AttributeError):
            req.url = "changed"  # type: ignore[misc]

    def test_is_hashable(self) -> None:
        """Test that ScrollRequest is hashable."""
        req = ScrollRequest.from_line("scroll://example.com/ en")
        req_set = {req}
        assert req in req_set
