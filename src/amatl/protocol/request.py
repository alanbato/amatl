"""Scroll protocol request representation.

Scroll request format: URL SP LanguageList CRLF
Metadata request format: URL SP + LanguageList CRLF

The + prefix before the language list indicates a metadata/abstract request.
"""

from __future__ import annotations

from dataclasses import dataclass

from .constants import CRLF, MAX_REQUEST_SIZE
from .language import LanguageTag, parse_language_list


@dataclass(frozen=True)
class ScrollRequest:
    """Represents a Scroll protocol request.

    A Scroll request consists of a URL, a list of BCP47 language tags,
    and optionally a metadata request flag (indicated by + prefix).

    Attributes:
        url: Absolute URL with scroll:// scheme.
        languages: Tuple of requested language tags (BCP47).
        is_metadata_request: True if request has + prefix for metadata.

    Examples:
        >>> req = ScrollRequest.from_line("scroll://example.com/page en-US,fr")
        >>> req.url
        'scroll://example.com/page'
        >>> len(req.languages)
        2
        >>> req.languages[0].language
        'en'

        >>> meta_req = ScrollRequest.from_line("scroll://example.com/page +en")
        >>> meta_req.is_metadata_request
        True
    """

    url: str
    languages: tuple[LanguageTag, ...]
    is_metadata_request: bool = False

    @classmethod
    def from_line(cls, line: str) -> ScrollRequest:
        """Parse a Scroll request from request line.

        Args:
            line: Request line (without CRLF).
                  Format: "URL LanguageList" or "URL +LanguageList"

        Returns:
            Parsed ScrollRequest instance.

        Raises:
            ValueError: If request is invalid or malformed.

        Examples:
            >>> req = ScrollRequest.from_line("scroll://example.com/ en")
            >>> req.url
            'scroll://example.com/'

            >>> req = ScrollRequest.from_line("scroll://example.com/ +en,fr")
            >>> req.is_metadata_request
            True
            >>> len(req.languages)
            2
        """
        if not line:
            raise ValueError("Request line cannot be empty")

        parts = line.split(" ", 1)
        if len(parts) != 2:
            raise ValueError(
                f"Invalid request format: expected 'URL LanguageList', "
                f"got {len(parts)} parts"
            )

        url, lang_part = parts

        if not url:
            raise ValueError("URL cannot be empty")

        if not lang_part:
            raise ValueError("Language list cannot be empty")

        # Check for metadata request prefix
        is_metadata = lang_part.startswith("+")
        if is_metadata:
            lang_part = lang_part[1:]  # Remove + prefix

        if not lang_part:
            raise ValueError("Language list cannot be empty after + prefix")

        # Parse language list
        try:
            languages = parse_language_list(lang_part)
        except ValueError as e:
            raise ValueError(f"Invalid language list: {e}") from e

        return cls(
            url=url,
            languages=languages,
            is_metadata_request=is_metadata,
        )

    def to_bytes(self) -> bytes:
        """Serialize request to bytes for transmission.

        Returns:
            UTF-8 encoded request with CRLF.

        Raises:
            ValueError: If serialized request exceeds MAX_REQUEST_SIZE.

        Examples:
            >>> req = ScrollRequest.from_line("scroll://example.com/ en")
            >>> req.to_bytes()
            b'scroll://example.com/ en\\r\\n'
        """
        lang_str = ",".join(str(tag) for tag in self.languages)
        if self.is_metadata_request:
            lang_str = "+" + lang_str

        request_line = f"{self.url} {lang_str}"
        request_bytes = request_line.encode("utf-8") + CRLF

        if len(request_bytes) > MAX_REQUEST_SIZE:
            raise ValueError(
                f"Request too large: {len(request_bytes)} bytes "
                f"(max {MAX_REQUEST_SIZE})"
            )

        return request_bytes

    @property
    def primary_language(self) -> LanguageTag | None:
        """Get the first (primary) language from the list.

        Returns:
            First language tag or None if list is empty.

        Examples:
            >>> req = ScrollRequest.from_line("scroll://example.com/ en-US,fr")
            >>> req.primary_language.language
            'en'
        """
        return self.languages[0] if self.languages else None

    def __str__(self) -> str:
        """Return human-readable representation."""
        prefix = "+" if self.is_metadata_request else ""
        langs = ",".join(str(t) for t in self.languages)
        return f"ScrollRequest({self.url}, {prefix}{langs})"
