"""BCP47 language tag handling for Scroll protocol.

This module provides parsing and validation for BCP47 language tags,
which are used in every Scroll protocol request for language negotiation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# BCP47 regex pattern for common cases
# Matches: language[-script][-region][-variant]*
# Examples: en, en-US, zh-Hans, zh-Hans-CN, sr-Latn-RS
_BCP47_PATTERN = re.compile(
    r"^(?P<language>[a-zA-Z]{2,3})"
    r"(?:-(?P<script>[a-zA-Z]{4}))?"
    r"(?:-(?P<region>[a-zA-Z]{2}|[0-9]{3}))?"
    r"(?P<variants>(?:-(?:[a-zA-Z0-9]{5,8}|[0-9][a-zA-Z0-9]{3}))*)$",
    re.IGNORECASE,
)


@dataclass(frozen=True, eq=False)
class LanguageTag:
    """Parsed BCP47 language tag.

    BCP47 defines a syntax for language identification tags. This class
    provides structured access to the parsed components.

    Attributes:
        language: Primary language subtag (e.g., "en", "fr", "zh").
        script: Script subtag (e.g., "Latn", "Hans"), optional.
        region: Region subtag (e.g., "US", "GB", "419"), optional.
        variants: Tuple of variant subtags, optional.
        original: The original tag string as provided.

    Examples:
        >>> tag = LanguageTag.from_bcp47("en-US")
        >>> tag.language
        'en'
        >>> tag.region
        'US'
        >>> tag.matches("en")
        True
    """

    language: str
    script: str | None = None
    region: str | None = None
    variants: tuple[str, ...] = field(default_factory=tuple)
    original: str = ""

    @classmethod
    def from_bcp47(cls, tag: str) -> LanguageTag:
        """Parse a BCP47 language tag.

        Args:
            tag: BCP47 language tag string (e.g., "en-US", "zh-Hans-CN").

        Returns:
            Parsed LanguageTag instance.

        Raises:
            ValueError: If tag is invalid or malformed.

        Examples:
            >>> tag = LanguageTag.from_bcp47("en-US")
            >>> tag.language
            'en'
            >>> tag.region
            'US'

            >>> tag = LanguageTag.from_bcp47("zh-Hans-CN")
            >>> tag.script
            'Hans'
        """
        if not tag:
            raise ValueError("Language tag cannot be empty")

        tag = tag.strip()
        match = _BCP47_PATTERN.match(tag)

        if not match:
            raise ValueError(f"Invalid BCP47 language tag: {tag!r}")

        groups = match.groupdict()

        # Parse variants (come as a single string like "-variant1-variant2")
        variants_str = groups.get("variants", "") or ""
        variants = tuple(v for v in variants_str.split("-") if v)

        # Normalize according to BCP47 conventions:
        # - language: lowercase
        # - script: title case
        # - region: uppercase
        language = groups["language"].lower()
        script = groups.get("script")
        if script:
            script = script.title()
        region = groups.get("region")
        if region:
            region = region.upper()

        return cls(
            language=language,
            script=script,
            region=region,
            variants=variants,
            original=tag,
        )

    def matches(self, other: str | LanguageTag) -> bool:
        """Check if this tag matches another tag (language matching).

        Uses basic language matching: more specific tags match less specific
        ones (e.g., "en-US" matches "en"). The comparison is case-insensitive.

        Args:
            other: Language tag to match against (string or LanguageTag).

        Returns:
            True if tags match.

        Examples:
            >>> tag = LanguageTag.from_bcp47("en-US")
            >>> tag.matches("en")
            True
            >>> tag.matches("en-US")
            True
            >>> tag.matches("fr")
            False
        """
        if isinstance(other, str):
            try:
                other = LanguageTag.from_bcp47(other)
            except ValueError:
                return False

        # Language must match
        if self.language != other.language:
            return False

        # If other specifies script, it must match
        if other.script and self.script != other.script:
            return False

        # If other specifies region, it must match
        if other.region and self.region != other.region:
            return False

        return True

    def to_string(self) -> str:
        """Convert back to BCP47 string format.

        Returns:
            BCP47 language tag string.

        Examples:
            >>> tag = LanguageTag.from_bcp47("en-US")
            >>> tag.to_string()
            'en-US'
        """
        parts = [self.language]

        if self.script:
            parts.append(self.script)

        if self.region:
            parts.append(self.region)

        parts.extend(self.variants)

        return "-".join(parts)

    def __str__(self) -> str:
        """Return BCP47 string representation."""
        return self.to_string()

    def __eq__(self, other: object) -> bool:
        """Compare language tags.

        Supports comparison with both LanguageTag instances and strings.
        String comparison parses the string as a BCP47 tag first.
        """
        if isinstance(other, LanguageTag):
            return (
                self.language == other.language
                and self.script == other.script
                and self.region == other.region
                and self.variants == other.variants
            )
        if isinstance(other, str):
            try:
                return self == LanguageTag.from_bcp47(other)
            except ValueError:
                return False
        return NotImplemented

    def __hash__(self) -> int:
        """Make LanguageTag hashable for use in sets and as dict keys."""
        return hash((self.language, self.script, self.region, self.variants))


def parse_language_list(languages: str) -> tuple[LanguageTag, ...]:
    """Parse comma-delimited language list from request.

    Args:
        languages: Comma-delimited BCP47 tags (e.g., "en-US,fr,es").

    Returns:
        Tuple of parsed LanguageTag instances.

    Raises:
        ValueError: If any tag is invalid or list is empty.

    Examples:
        >>> tags = parse_language_list("en-US,fr,es")
        >>> len(tags)
        3
        >>> tags[0].language
        'en'
    """
    if not languages or not languages.strip():
        raise ValueError("Language list cannot be empty")

    tags = []
    for tag_str in languages.split(","):
        tag_str = tag_str.strip()
        if tag_str:
            tags.append(LanguageTag.from_bcp47(tag_str))

    if not tags:
        raise ValueError("Language list cannot be empty")

    return tuple(tags)


def validate_language_tag(tag: str) -> None:
    """Validate a BCP47 language tag.

    Args:
        tag: Language tag to validate.

    Raises:
        ValueError: If tag is invalid.

    Examples:
        >>> validate_language_tag("en-US")  # OK
        >>> validate_language_tag("invalid!")  # Raises ValueError
    """
    LanguageTag.from_bcp47(tag)
