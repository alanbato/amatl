"""Scroll protocol status codes with UDC-based classification.

This module provides the StatusCode enum with all Scroll protocol status codes
and utility functions for interpreting them. Status codes 20-29 use Universal
Decimal Classification (UDC) for content categorization.
"""

from enum import IntEnum


class StatusCode(IntEnum):
    """Scroll protocol status codes.

    Status codes are two-digit integers where the first digit represents the
    general category of the response. Status codes 20-29 use UDC classification
    in the second digit:

    - 20: General, CS, Reference, News (0xx in UDC)
    - 21: Philosophy, Psychology (1xx)
    - 22: Religion, Theology (2xx)
    - 23: Social Sciences (3xx)
    - 24: Default, Unclassed (no UDC)
    - 25: Mathematics, Natural Science (5xx)
    - 26: Applied Science, Medicine, Technology (6xx)
    - 27: Arts, Entertainment, Sport (7xx)
    - 28: Linguistics, Literature, Blogs (8xx)
    - 29: Geography, History, Biography (9xx)
    """

    # Input (10-19)
    INPUT = 10
    """Server needs input from client."""

    SENSITIVE_INPUT = 11
    """Server needs sensitive input (password, etc.)."""

    # Success with UDC categories (20-29)
    SUCCESS_GENERAL = 20
    """General works, CS, Reference, News (UDC 0xx)."""

    SUCCESS_PHILOSOPHY = 21
    """Philosophy, Psychology (UDC 1xx)."""

    SUCCESS_RELIGION = 22
    """Religion, Theology (UDC 2xx)."""

    SUCCESS_SOCIAL = 23
    """Social Sciences, Law, Politics (UDC 3xx)."""

    SUCCESS_DEFAULT = 24
    """Default, Miscellaneous, Unclassed."""

    SUCCESS_MATH = 25
    """Mathematics, Natural Science (UDC 5xx)."""

    SUCCESS_APPLIED = 26
    """Applied Science, Medicine, Technology (UDC 6xx)."""

    SUCCESS_ARTS = 27
    """Arts, Entertainment, Sport (UDC 7xx)."""

    SUCCESS_LINGUISTICS = 28
    """Linguistics, Literature, Blogs (UDC 8xx)."""

    SUCCESS_GEOGRAPHY = 29
    """Geography, History, Biography (UDC 9xx)."""

    # Redirect (30-39)
    REDIRECT_TEMPORARY = 30
    """Temporary redirect."""

    REDIRECT_PERMANENT = 31
    """Permanent redirect."""

    # Temporary failure (40-49)
    TEMPORARY_FAILURE = 40
    """Generic temporary failure."""

    SERVER_UNAVAILABLE = 41
    """Server unavailable."""

    CGI_ERROR = 42
    """CGI script error."""

    PROXY_ERROR = 43
    """Proxy error."""

    SLOW_DOWN = 44
    """Rate limiting - slow down."""

    # Permanent failure (50-59)
    PERMANENT_FAILURE = 50
    """Generic permanent failure."""

    NOT_FOUND = 51
    """Resource not found."""

    GONE = 52
    """Resource permanently gone."""

    PROXY_REQUEST_REFUSED = 53
    """Proxy request refused."""

    BAD_REQUEST = 59
    """Malformed request."""

    # Client certificate (60-69)
    CLIENT_CERTIFICATE_REQUIRED = 60
    """Client certificate required."""

    CERTIFICATE_NOT_AUTHORIZED = 61
    """Certificate not authorized."""

    CERTIFICATE_NOT_VALID = 62
    """Certificate not valid."""

    @property
    def is_success(self) -> bool:
        """Check if this is a success status (20-29)."""
        return 20 <= self.value < 30

    @property
    def is_input(self) -> bool:
        """Check if this requires input (10-19)."""
        return 10 <= self.value < 20

    @property
    def is_redirect(self) -> bool:
        """Check if this is a redirect (30-39)."""
        return 30 <= self.value < 40

    @property
    def is_error(self) -> bool:
        """Check if this is an error (40-69)."""
        return 40 <= self.value < 70

    @property
    def udc_category(self) -> int | None:
        """Get UDC category digit for success responses.

        Returns:
            UDC category (0-9) or None if not a success status.
        """
        if self.is_success:
            return self.value - 20
        return None


# UDC category names for success status codes
_UDC_CATEGORIES = [
    "General",
    "Philosophy",
    "Religion",
    "Social",
    "Default",
    "Math",
    "Applied",
    "Arts",
    "Linguistics",
    "Geography",
]


def is_success(status: int) -> bool:
    """Check if status indicates success (20-29).

    Args:
        status: Scroll status code.

    Returns:
        True if status is in the success range (20-29).

    Examples:
        >>> is_success(20)
        True
        >>> is_success(51)
        False
    """
    return 20 <= status < 30


def is_input(status: int) -> bool:
    """Check if status requires input (10-19).

    Args:
        status: Scroll status code.

    Returns:
        True if status is in the input range (10-19).

    Examples:
        >>> is_input(10)
        True
        >>> is_input(20)
        False
    """
    return 10 <= status < 20


def is_redirect(status: int) -> bool:
    """Check if status indicates redirect (30-39).

    Args:
        status: Scroll status code.

    Returns:
        True if status is in the redirect range (30-39).

    Examples:
        >>> is_redirect(30)
        True
        >>> is_redirect(20)
        False
    """
    return 30 <= status < 40


def is_error(status: int) -> bool:
    """Check if status indicates error (40-69).

    Args:
        status: Scroll status code.

    Returns:
        True if status indicates any type of error (40-69).

    Examples:
        >>> is_error(51)
        True
        >>> is_error(20)
        False
    """
    return 40 <= status < 70


def interpret_status(status: int) -> str:
    """Return human-readable status category.

    Args:
        status: Scroll status code.

    Returns:
        Category name string.

    Examples:
        >>> interpret_status(20)
        'SUCCESS (General)'
        >>> interpret_status(51)
        'PERMANENT FAILURE'
        >>> interpret_status(30)
        'REDIRECT'
    """
    if 10 <= status < 20:
        return "INPUT"
    elif 20 <= status < 30:
        udc = status - 20
        return f"SUCCESS ({_UDC_CATEGORIES[udc]})"
    elif 30 <= status < 40:
        return "REDIRECT"
    elif 40 <= status < 50:
        return "TEMPORARY FAILURE"
    elif 50 <= status < 60:
        return "PERMANENT FAILURE"
    elif 60 <= status < 70:
        return "CLIENT CERTIFICATE"
    return "UNKNOWN"
