"""Metadata extraction from Scroll files.

This module provides utilities for extracting metadata from files,
including YAML frontmatter parsing and file system metadata fallback.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# YAML frontmatter pattern: content between --- delimiters at start of file
_FRONTMATTER_PATTERN = re.compile(
    r"^---\s*\n(.*?)\n---\s*\n",
    re.DOTALL,
)


@dataclass
class Metadata:
    """Extracted file metadata.

    Attributes:
        author: Author name.
        publish_date: ISO8601 UTC publish date.
        modification_date: ISO8601 UTC modification date.
        title: Document title (optional).
        category: Content category hint (optional, 0-9).

    Examples:
        >>> metadata = Metadata(
        ...     author="Alice",
        ...     publish_date="2024-01-01T00:00:00Z",
        ...     modification_date="2024-01-15T12:00:00Z",
        ... )
    """

    author: str = ""
    publish_date: str = ""
    modification_date: str = ""
    title: str | None = None
    category: int | None = None


class MetadataExtractor:
    """Extract metadata from files.

    Supports YAML frontmatter for structured metadata with fallback
    to file system metadata (modification time).

    Examples:
        >>> extractor = MetadataExtractor()
        >>> metadata = extractor.extract(Path("page.scroll"))
        >>> metadata.author
        'Alice'
    """

    def extract(self, path: Path, content: bytes | None = None) -> Metadata:
        """Extract metadata from a file.

        Attempts to parse YAML frontmatter if present, otherwise
        falls back to file system metadata.

        Args:
            path: Path to the file.
            content: Optional file content (avoids re-reading).

        Returns:
            Extracted Metadata instance.

        Examples:
            >>> extractor = MetadataExtractor()
            >>> metadata = extractor.extract(Path("page.scroll"))
        """
        # Get file content if not provided
        if content is None:
            try:
                content = path.read_bytes()
            except OSError:
                return self._fallback_metadata(path)

        # Try to decode as text for frontmatter parsing
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            # Binary file, use fallback
            return self._fallback_metadata(path)

        # Try to parse frontmatter
        frontmatter = self._parse_frontmatter(text)
        if frontmatter:
            return self._metadata_from_frontmatter(frontmatter, path)

        # Fallback to file system metadata
        return self._fallback_metadata(path)

    def _parse_frontmatter(self, text: str) -> dict[str, Any] | None:
        """Parse YAML frontmatter from text.

        Args:
            text: File content as string.

        Returns:
            Parsed frontmatter dict or None if not found.
        """
        match = _FRONTMATTER_PATTERN.match(text)
        if not match:
            return None

        frontmatter_text = match.group(1)

        # Simple YAML-like parsing (key: value pairs)
        # This avoids adding PyYAML as a dependency
        result: dict[str, Any] = {}
        for line in frontmatter_text.split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if ":" in line:
                key, _, value = line.partition(":")
                key = key.strip().lower()
                value = value.strip()

                # Remove quotes if present
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]

                result[key] = value

        return result if result else None

    def _metadata_from_frontmatter(
        self, frontmatter: dict[str, Any], path: Path
    ) -> Metadata:
        """Create Metadata from parsed frontmatter.

        Args:
            frontmatter: Parsed frontmatter dict.
            path: Path to file (for mtime fallback).

        Returns:
            Metadata instance.
        """
        author = str(frontmatter.get("author", ""))

        # Parse dates - support multiple common keys
        publish_date = frontmatter.get("date") or frontmatter.get("published") or ""
        if publish_date:
            publish_date = self._normalize_date(str(publish_date))

        mod_date = frontmatter.get("modified") or frontmatter.get("updated") or ""
        if mod_date:
            mod_date = self._normalize_date(str(mod_date))
        else:
            # Use file mtime as modification date
            mod_date = self._get_mtime(path)

        title = frontmatter.get("title")
        if title:
            title = str(title)

        # Category can be specified directly
        category = None
        cat_value = frontmatter.get("category")
        if cat_value is not None:
            try:
                category = int(cat_value)
                if category < 0 or category > 9:
                    category = None
            except (ValueError, TypeError):
                pass

        return Metadata(
            author=author,
            publish_date=publish_date,
            modification_date=mod_date,
            title=title,
            category=category,
        )

    def _fallback_metadata(self, path: Path) -> Metadata:
        """Create Metadata from file system only.

        Args:
            path: Path to file.

        Returns:
            Metadata with just modification_date from mtime.
        """
        return Metadata(modification_date=self._get_mtime(path))

    def _get_mtime(self, path: Path) -> str:
        """Get file modification time as ISO8601 string.

        Args:
            path: Path to file.

        Returns:
            ISO8601 UTC timestamp string.
        """
        try:
            mtime = path.stat().st_mtime
            dt = datetime.fromtimestamp(mtime, tz=timezone.utc)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except OSError:
            return ""

    def _normalize_date(self, date_str: str) -> str:
        """Normalize date string to ISO8601 UTC format.

        Args:
            date_str: Date string in various formats.

        Returns:
            ISO8601 UTC timestamp or original string if parsing fails.
        """
        # Already in ISO8601 format with Z suffix
        if date_str.endswith("Z"):
            return date_str

        # Try common date formats
        formats = [
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d",
        ]

        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                # Assume UTC if no timezone
                dt = dt.replace(tzinfo=timezone.utc)
                return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                continue

        # Return as-is if we can't parse
        return date_str


def strip_frontmatter(content: bytes) -> bytes:
    """Remove YAML frontmatter from content.

    Args:
        content: File content with potential frontmatter.

    Returns:
        Content with frontmatter removed.
    """
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return content

    match = _FRONTMATTER_PATTERN.match(text)
    if match:
        # Return content after frontmatter
        return text[match.end() :].encode("utf-8")

    return content
