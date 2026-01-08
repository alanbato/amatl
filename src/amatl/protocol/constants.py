"""Scroll protocol constants.

This module defines constants used throughout the Scroll protocol implementation.
"""

# Network
DEFAULT_PORT: int = 5699
"""Default TCP port for Scroll protocol."""

# Protocol markers
CRLF: bytes = b"\r\n"
"""Line terminator for Scroll protocol."""

# Protocol limits
MAX_REQUEST_SIZE: int = 1024
"""Maximum size of request line in bytes (URL + languages + CRLF)."""

MAX_URL_LENGTH: int = 800
"""Maximum URL length in bytes."""

MAX_LANGUAGE_LIST_LENGTH: int = 200
"""Maximum length of language list in bytes."""

MAX_META_LENGTH: int = 1024
"""Maximum length of meta field (MIME type or error message)."""

MAX_AUTHOR_LENGTH: int = 256
"""Maximum length of author field."""

MAX_DATE_LENGTH: int = 32
"""Maximum length of date fields (ISO8601)."""

# MIME types
MIME_TYPE_SCROLLTEXT: str = "text/scroll"
"""MIME type for Scrolltext markup format."""

MIME_TYPE_PLAIN_TEXT: str = "text/plain"
"""MIME type for plain text."""

# Timeouts
REQUEST_TIMEOUT: float = 30.0
"""Default request timeout in seconds."""

# Status code ranges (UDC-based)
STATUS_INPUT: range = range(10, 20)
"""Status codes 10-19: INPUT - Server needs input."""

STATUS_SUCCESS: range = range(20, 30)
"""Status codes 20-29: SUCCESS - UDC category in second digit."""

STATUS_REDIRECT: range = range(30, 40)
"""Status codes 30-39: REDIRECT."""

STATUS_TEMPORARY_FAILURE: range = range(40, 50)
"""Status codes 40-49: TEMPORARY FAILURE."""

STATUS_PERMANENT_FAILURE: range = range(50, 60)
"""Status codes 50-59: PERMANENT FAILURE."""

STATUS_CLIENT_CERT: range = range(60, 70)
"""Status codes 60-69: CLIENT CERTIFICATE REQUIRED."""
