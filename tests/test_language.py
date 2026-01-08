"""Tests for BCP47 language tag handling."""

import pytest

from amatl.protocol.language import (
    LanguageTag,
    parse_language_list,
    validate_language_tag,
)


class TestLanguageTag:
    """Tests for LanguageTag dataclass."""

    def test_parse_simple_language(self) -> None:
        """Test parsing simple language code."""
        tag = LanguageTag.from_bcp47("en")
        assert tag.language == "en"
        assert tag.script is None
        assert tag.region is None
        assert tag.variants == ()

    def test_parse_language_with_region(self) -> None:
        """Test parsing language with region code."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag.language == "en"
        assert tag.region == "US"
        assert tag.script is None

    def test_parse_language_with_script(self) -> None:
        """Test parsing language with script code."""
        tag = LanguageTag.from_bcp47("zh-Hans")
        assert tag.language == "zh"
        assert tag.script == "Hans"
        assert tag.region is None

    def test_parse_full_tag(self) -> None:
        """Test parsing tag with all components."""
        tag = LanguageTag.from_bcp47("zh-Hans-CN")
        assert tag.language == "zh"
        assert tag.script == "Hans"
        assert tag.region == "CN"

    def test_normalization_language_lowercase(self) -> None:
        """Test that language is normalized to lowercase."""
        tag = LanguageTag.from_bcp47("EN")
        assert tag.language == "en"

    def test_normalization_script_titlecase(self) -> None:
        """Test that script is normalized to title case."""
        tag = LanguageTag.from_bcp47("zh-hans")
        assert tag.script == "Hans"

    def test_normalization_region_uppercase(self) -> None:
        """Test that region is normalized to uppercase."""
        tag = LanguageTag.from_bcp47("en-us")
        assert tag.region == "US"

    def test_original_preserved(self) -> None:
        """Test that original tag string is preserved."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag.original == "en-US"

    def test_invalid_empty_tag(self) -> None:
        """Test that empty tag raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            LanguageTag.from_bcp47("")

    def test_invalid_tag_format(self) -> None:
        """Test that invalid format raises ValueError."""
        with pytest.raises(ValueError, match="Invalid BCP47"):
            LanguageTag.from_bcp47("123")

        with pytest.raises(ValueError, match="Invalid BCP47"):
            LanguageTag.from_bcp47("e")  # Too short

    def test_to_string(self) -> None:
        """Test converting tag back to string."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag.to_string() == "en-US"

        tag = LanguageTag.from_bcp47("zh-Hans-CN")
        assert tag.to_string() == "zh-Hans-CN"

    def test_str_representation(self) -> None:
        """Test __str__ returns BCP47 format."""
        tag = LanguageTag.from_bcp47("fr")
        assert str(tag) == "fr"


class TestLanguageTagMatching:
    """Tests for language tag matching."""

    def test_exact_match(self) -> None:
        """Test exact language match."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag.matches("en-US") is True

    def test_language_match_ignores_region(self) -> None:
        """Test that specific tag matches less specific."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag.matches("en") is True

    def test_language_mismatch(self) -> None:
        """Test that different languages don't match."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag.matches("fr") is False
        assert tag.matches("fr-FR") is False

    def test_region_mismatch(self) -> None:
        """Test that region must match when specified."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag.matches("en-GB") is False

    def test_script_mismatch(self) -> None:
        """Test that script must match when specified."""
        tag = LanguageTag.from_bcp47("zh-Hans")
        assert tag.matches("zh-Hant") is False
        assert tag.matches("zh") is True

    def test_matches_with_language_tag_object(self) -> None:
        """Test matching against LanguageTag object."""
        tag1 = LanguageTag.from_bcp47("en-US")
        tag2 = LanguageTag.from_bcp47("en")
        assert tag1.matches(tag2) is True

    def test_matches_invalid_string(self) -> None:
        """Test matching against invalid string returns False."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag.matches("invalid!") is False


class TestLanguageTagEquality:
    """Tests for language tag equality."""

    def test_equal_tags(self) -> None:
        """Test equality of identical tags."""
        tag1 = LanguageTag.from_bcp47("en-US")
        tag2 = LanguageTag.from_bcp47("en-US")
        assert tag1 == tag2

    def test_equal_with_different_case(self) -> None:
        """Test equality is case-insensitive due to normalization."""
        tag1 = LanguageTag.from_bcp47("en-us")
        tag2 = LanguageTag.from_bcp47("EN-US")
        assert tag1 == tag2

    def test_not_equal_different_region(self) -> None:
        """Test inequality with different region."""
        tag1 = LanguageTag.from_bcp47("en-US")
        tag2 = LanguageTag.from_bcp47("en-GB")
        assert tag1 != tag2

    def test_equal_with_string(self) -> None:
        """Test equality comparison with string."""
        tag = LanguageTag.from_bcp47("en-US")
        assert tag == "en-US"
        assert tag == "en-us"  # Case insensitive

    def test_hashable(self) -> None:
        """Test that LanguageTag is hashable."""
        tag = LanguageTag.from_bcp47("en-US")
        tag_set = {tag}
        assert tag in tag_set


class TestParseLanguageList:
    """Tests for parse_language_list function."""

    def test_single_language(self) -> None:
        """Test parsing single language."""
        tags = parse_language_list("en")
        assert len(tags) == 1
        assert tags[0].language == "en"

    def test_multiple_languages(self) -> None:
        """Test parsing comma-separated languages."""
        tags = parse_language_list("en-US,fr,es")
        assert len(tags) == 3
        assert tags[0].language == "en"
        assert tags[0].region == "US"
        assert tags[1].language == "fr"
        assert tags[2].language == "es"

    def test_whitespace_handling(self) -> None:
        """Test that whitespace around tags is handled."""
        tags = parse_language_list("en , fr , es")
        assert len(tags) == 3
        assert tags[0].language == "en"
        assert tags[1].language == "fr"

    def test_empty_list_raises(self) -> None:
        """Test that empty list raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            parse_language_list("")

        with pytest.raises(ValueError, match="cannot be empty"):
            parse_language_list("   ")

    def test_returns_tuple(self) -> None:
        """Test that result is a tuple (immutable)."""
        tags = parse_language_list("en,fr")
        assert isinstance(tags, tuple)


class TestValidateLanguageTag:
    """Tests for validate_language_tag function."""

    def test_valid_tag(self) -> None:
        """Test that valid tag doesn't raise."""
        validate_language_tag("en-US")  # Should not raise

    def test_invalid_tag_raises(self) -> None:
        """Test that invalid tag raises ValueError."""
        with pytest.raises(ValueError):
            validate_language_tag("invalid!")
