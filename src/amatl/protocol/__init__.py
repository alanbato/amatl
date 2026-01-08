"""Scroll protocol core definitions.

This package contains the core protocol definitions for Scroll:
- Request/response dataclasses
- Status codes with UDC classification
- BCP47 language tag handling
- Protocol constants
"""

from .constants import (
    CRLF,
    DEFAULT_PORT,
    MAX_AUTHOR_LENGTH,
    MAX_DATE_LENGTH,
    MAX_LANGUAGE_LIST_LENGTH,
    MAX_META_LENGTH,
    MAX_REQUEST_SIZE,
    MAX_URL_LENGTH,
    MIME_TYPE_PLAIN_TEXT,
    MIME_TYPE_SCROLLTEXT,
    REQUEST_TIMEOUT,
    STATUS_CLIENT_CERT,
    STATUS_INPUT,
    STATUS_PERMANENT_FAILURE,
    STATUS_REDIRECT,
    STATUS_SUCCESS,
    STATUS_TEMPORARY_FAILURE,
)
from .language import LanguageTag, parse_language_list, validate_language_tag
from .request import ScrollRequest
from .response import ScrollResponse
from .status import (
    StatusCode,
    interpret_status,
    is_error,
    is_input,
    is_redirect,
    is_success,
)

__all__ = [
    # Constants
    "CRLF",
    "DEFAULT_PORT",
    "MAX_AUTHOR_LENGTH",
    "MAX_DATE_LENGTH",
    "MAX_LANGUAGE_LIST_LENGTH",
    "MAX_META_LENGTH",
    "MAX_REQUEST_SIZE",
    "MAX_URL_LENGTH",
    "MIME_TYPE_PLAIN_TEXT",
    "MIME_TYPE_SCROLLTEXT",
    "REQUEST_TIMEOUT",
    # Status ranges
    "STATUS_CLIENT_CERT",
    "STATUS_INPUT",
    "STATUS_PERMANENT_FAILURE",
    "STATUS_REDIRECT",
    "STATUS_SUCCESS",
    "STATUS_TEMPORARY_FAILURE",
    # Language
    "LanguageTag",
    "parse_language_list",
    "validate_language_tag",
    # Request/Response
    "ScrollRequest",
    "ScrollResponse",
    # Status
    "StatusCode",
    "interpret_status",
    "is_error",
    "is_input",
    "is_redirect",
    "is_success",
]
