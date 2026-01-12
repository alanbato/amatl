"""URL parsing and validation for Scroll protocol.

Scroll URLs use the scroll:// scheme with default port 5699.
"""

from __future__ import annotations

from typing import NamedTuple
from urllib.parse import urlparse, urlunparse

from ..protocol.constants import DEFAULT_PORT, MAX_URL_LENGTH


class ParsedURL(NamedTuple):
    """Parsed Scroll URL components.

    Attributes:
        scheme: URL scheme (should be 'scroll').
        hostname: Server hostname.
        port: Server port (defaults to 5699).
        path: URL path (defaults to '/').
        query: Query string (optional, though rare in Scroll).
        normalized: Normalized URL string.

    Examples:
        >>> parsed = parse_url('scroll://example.com/hello')
        >>> parsed.hostname
        'example.com'
        >>> parsed.port
        5699
    """

    scheme: str
    hostname: str
    port: int
    path: str
    query: str
    normalized: str


def parse_url(url: str) -> ParsedURL:
    """Parse a Scroll URL.

    Args:
        url: Scroll URL string (e.g., 'scroll://example.com/page').

    Returns:
        ParsedURL with extracted components.

    Raises:
        ValueError: If URL is invalid or malformed.

    Examples:
        >>> parsed = parse_url('scroll://example.com/hello')
        >>> parsed.hostname
        'example.com'
        >>> parsed.port
        5699
        >>> parsed.path
        '/hello'

        >>> parsed = parse_url('scroll://example.com:8080/page')
        >>> parsed.port
        8080
    """
    if not url:
        raise ValueError("URL cannot be empty")

    parsed = urlparse(url)

    # Validate scheme
    if not parsed.scheme:
        raise ValueError(f"URL missing scheme: {url}")

    if parsed.scheme.lower() != "scroll":
        raise ValueError(f"Invalid scheme '{parsed.scheme}': expected 'scroll'")

    # Validate hostname
    if not parsed.hostname:
        raise ValueError(f"URL must include hostname: {url}")

    # Reject userinfo (security concern)
    if parsed.username or parsed.password:
        raise ValueError(f"URL must not contain userinfo (user:password): {url}")

    # Reject fragments (per protocol)
    if parsed.fragment:
        raise ValueError(f"URL must not contain fragment: {url}")

    # Reject URI parameters (per protocol spec)
    # Note: urlparse only populates params for known schemes like http,
    # so we also check for semicolons in the path directly
    if parsed.params or ";" in (parsed.path or ""):
        raise ValueError(f"URL must not contain URI parameters: {url}")

    # Get port (default to 5699)
    port = parsed.port if parsed.port is not None else DEFAULT_PORT

    # Normalize path
    path = parsed.path if parsed.path else "/"

    # Build normalized URL
    if port == DEFAULT_PORT:
        host_part = parsed.hostname
    else:
        host_part = f"{parsed.hostname}:{port}"

    normalized = urlunparse(("scroll", host_part, path, "", parsed.query, ""))

    return ParsedURL(
        scheme="scroll",
        hostname=parsed.hostname,
        port=port,
        path=path,
        query=parsed.query or "",
        normalized=normalized,
    )


def validate_url(url: str) -> None:
    """Validate a Scroll URL for protocol compliance.

    Args:
        url: URL to validate.

    Raises:
        ValueError: If URL is invalid or exceeds limits.

    Examples:
        >>> validate_url('scroll://example.com/')  # OK
        >>> validate_url('http://example.com/')  # Raises ValueError
    """
    # Check length
    url_bytes = url.encode("utf-8")
    if len(url_bytes) > MAX_URL_LENGTH:
        raise ValueError(f"URL too long: {len(url_bytes)} bytes (max {MAX_URL_LENGTH})")

    # Parse to validate structure
    parse_url(url)


def normalize_url(url: str) -> str:
    """Normalize a Scroll URL to canonical form.

    Args:
        url: Scroll URL to normalize.

    Returns:
        Normalized URL string.

    Raises:
        ValueError: If URL is invalid.

    Examples:
        >>> normalize_url('scroll://example.com')
        'scroll://example.com/'
        >>> normalize_url('scroll://example.com:5699/path')
        'scroll://example.com/path'
    """
    parsed = parse_url(url)
    return parsed.normalized


def build_url(
    hostname: str,
    path: str = "/",
    port: int = DEFAULT_PORT,
    query: str = "",
) -> str:
    """Build a Scroll URL from components.

    Args:
        hostname: Server hostname.
        path: URL path (must start with /).
        port: Server port.
        query: Query string (optional).

    Returns:
        Normalized Scroll URL.

    Raises:
        ValueError: If hostname is empty or path doesn't start with /.

    Examples:
        >>> build_url('example.com', '/hello')
        'scroll://example.com/hello'
        >>> build_url('example.com', '/page', port=8080)
        'scroll://example.com:8080/page'
    """
    if not hostname:
        raise ValueError("Hostname cannot be empty")

    if not path.startswith("/"):
        path = "/" + path

    if port == DEFAULT_PORT:
        host_part = hostname
    else:
        host_part = f"{hostname}:{port}"

    url = f"scroll://{host_part}{path}"

    if query:
        url = f"{url}?{query}"

    return url


def is_scroll_url(url: str) -> bool:
    """Check if string is a valid Scroll URL.

    Args:
        url: URL to check.

    Returns:
        True if valid Scroll URL, False otherwise.

    Examples:
        >>> is_scroll_url('scroll://example.com/')
        True
        >>> is_scroll_url('http://example.com/')
        False
        >>> is_scroll_url('not a url')
        False
    """
    try:
        validate_url(url)
        return True
    except ValueError:
        return False
