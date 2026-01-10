"""Content categorization for UDC-based status codes.

This module provides utilities for mapping content to Universal Decimal
Classification (UDC) categories, which determine the success status code
(20-29) in Scroll protocol responses.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fnmatch import fnmatch
from pathlib import Path

from amatl.protocol import StatusCode


class ContentCategory(Enum):
    """UDC-based content categories.

    Each category corresponds to a success status code (20-29) in the
    Scroll protocol. The second digit indicates the content type.

    Attributes:
        GENERAL: CS, Reference, News (status 20)
        PHILOSOPHY: Philosophy, Psychology (status 21)
        RELIGION: Religion, Theology (status 22)
        SOCIAL: Social Sciences, Law, Politics (status 23)
        DEFAULT: Misc, Unclassed (status 24)
        MATH: Mathematics, Natural Science (status 25)
        APPLIED: Applied Science, Medicine, Tech (status 26)
        ARTS: Arts, Entertainment, Sports (status 27)
        LINGUISTICS: Literature, Blogs (status 28)
        GEOGRAPHY: Geography, History, Biography (status 29)

    Examples:
        >>> category = ContentCategory.LINGUISTICS
        >>> category.to_status_code()
        <StatusCode.SUCCESS_LINGUISTICS: 28>
    """

    GENERAL = 0
    PHILOSOPHY = 1
    RELIGION = 2
    SOCIAL = 3
    DEFAULT = 4
    MATH = 5
    APPLIED = 6
    ARTS = 7
    LINGUISTICS = 8
    GEOGRAPHY = 9

    def to_status_code(self) -> StatusCode:
        """Convert category to Scroll status code.

        Returns:
            StatusCode enum value (20-29).

        Examples:
            >>> ContentCategory.ARTS.to_status_code()
            <StatusCode.SUCCESS_ARTS: 27>
        """
        status_map = {
            0: StatusCode.SUCCESS_GENERAL,
            1: StatusCode.SUCCESS_PHILOSOPHY,
            2: StatusCode.SUCCESS_RELIGION,
            3: StatusCode.SUCCESS_SOCIAL,
            4: StatusCode.SUCCESS_DEFAULT,
            5: StatusCode.SUCCESS_MATH,
            6: StatusCode.SUCCESS_APPLIED,
            7: StatusCode.SUCCESS_ARTS,
            8: StatusCode.SUCCESS_LINGUISTICS,
            9: StatusCode.SUCCESS_GEOGRAPHY,
        }
        return status_map[self.value]

    @classmethod
    def from_value(cls, value: int) -> ContentCategory:
        """Create category from integer value.

        Args:
            value: UDC category value (0-9).

        Returns:
            ContentCategory enum value.

        Raises:
            ValueError: If value is not 0-9.

        Examples:
            >>> ContentCategory.from_value(7)
            <ContentCategory.ARTS: 7>
        """
        if value < 0 or value > 9:
            raise ValueError(f"Category value must be 0-9, got {value}")
        return cls(value)


@dataclass
class CategoryRule:
    """Rule for categorizing content.

    Rules are matched in priority order. The first matching rule
    determines the category.

    Attributes:
        pattern: Glob pattern to match paths (e.g., "/blog/**").
        category_value: UDC category value (0-9).
        priority: Higher priority rules are checked first.

    Examples:
        >>> rule = CategoryRule(pattern="/blog/**", category_value=8)
        >>> rule.category
        <ContentCategory.LINGUISTICS: 8>
    """

    pattern: str
    category_value: int
    priority: int = 0

    @property
    def category(self) -> ContentCategory:
        """Get the content category for this rule."""
        return ContentCategory.from_value(self.category_value)

    def matches(self, path: str) -> bool:
        """Check if this rule matches a path.

        Args:
            path: URL path to check.

        Returns:
            True if the pattern matches the path.

        Examples:
            >>> rule = CategoryRule(pattern="/blog/**", category_value=8)
            >>> rule.matches("/blog/my-post.scroll")
            True
            >>> rule.matches("/docs/api.scroll")
            False
        """
        return fnmatch(path, self.pattern)


class ContentCatalog:
    """Map content to UDC categories.

    Applies path-based rules to determine content category, with
    fallback to the default category (24).

    Examples:
        >>> catalog = ContentCatalog()
        >>> catalog.add_rule(CategoryRule("/blog/**", 8))
        >>> category = catalog.categorize("/blog/my-post.scroll")
        >>> category
        <ContentCategory.LINGUISTICS: 8>
    """

    def __init__(self, rules: list[CategoryRule] | None = None) -> None:
        """Initialize catalog with optional rules.

        Args:
            rules: Initial list of category rules.
        """
        self._rules: list[CategoryRule] = []
        if rules:
            for rule in rules:
                self.add_rule(rule)

    def add_rule(self, rule: CategoryRule) -> None:
        """Add a categorization rule.

        Rules are sorted by priority (highest first).

        Args:
            rule: CategoryRule to add.

        Examples:
            >>> catalog = ContentCatalog()
            >>> catalog.add_rule(CategoryRule("/blog/**", 8, priority=10))
        """
        self._rules.append(rule)
        self._rules.sort(key=lambda r: r.priority, reverse=True)

    def categorize(
        self, path: str | Path, metadata_category: int | None = None
    ) -> ContentCategory:
        """Determine content category for a path.

        Checks rules in priority order. If metadata specifies a category,
        that takes precedence. Falls back to DEFAULT if no rule matches.

        Args:
            path: URL path or file path.
            metadata_category: Category from file metadata (0-9), if any.

        Returns:
            ContentCategory for the path.

        Examples:
            >>> catalog = ContentCatalog()
            >>> catalog.add_rule(CategoryRule("/blog/**", 8))
            >>> catalog.categorize("/blog/post.scroll")
            <ContentCategory.LINGUISTICS: 8>
            >>> catalog.categorize("/other/page.scroll")
            <ContentCategory.DEFAULT: 4>
        """
        # Metadata category takes precedence
        if metadata_category is not None:
            try:
                return ContentCategory.from_value(metadata_category)
            except ValueError:
                pass

        # Convert Path to string if needed
        path_str = str(path)

        # Ensure path starts with / for consistent matching
        if not path_str.startswith("/"):
            path_str = "/" + path_str

        # Check rules in priority order
        for rule in self._rules:
            if rule.matches(path_str):
                return rule.category

        # Default category
        return ContentCategory.DEFAULT

    @classmethod
    def with_defaults(cls) -> ContentCatalog:
        """Create catalog with sensible default rules.

        Returns:
            ContentCatalog with default rules for common patterns.

        Examples:
            >>> catalog = ContentCatalog.with_defaults()
            >>> catalog.categorize("/blog/post.scroll")
            <ContentCategory.LINGUISTICS: 8>
        """
        catalog = cls()

        # Add default rules (lower priority so user rules take precedence)
        default_rules = [
            # Blogs and personal writing
            CategoryRule("/blog/**", 8, priority=-100),
            CategoryRule("/posts/**", 8, priority=-100),
            # Documentation
            CategoryRule("/docs/**", 0, priority=-100),
            CategoryRule("/api/**", 0, priority=-100),
            # News and updates
            CategoryRule("/news/**", 0, priority=-100),
            # Science and math
            CategoryRule("/science/**", 5, priority=-100),
            CategoryRule("/math/**", 5, priority=-100),
            # Technology
            CategoryRule("/tech/**", 6, priority=-100),
            # Arts and media
            CategoryRule("/art/**", 7, priority=-100),
            CategoryRule("/music/**", 7, priority=-100),
            CategoryRule("/gallery/**", 7, priority=-100),
            # History
            CategoryRule("/history/**", 9, priority=-100),
        ]

        for rule in default_rules:
            catalog.add_rule(rule)

        return catalog
