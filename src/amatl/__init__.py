"""Amatl - Modern Scroll protocol implementation.

A Python implementation of the Scroll network protocol, featuring:
- Language negotiation with BCP47 tags
- UDC-based status codes for content classification
- Scrolltext markup support

Examples:
    Parse a scroll request:

    >>> from amatl import ScrollRequest
    >>> req = ScrollRequest.from_line("scroll://example.com/ en-US,fr")
    >>> req.primary_language.language
    'en'

    Create a response:

    >>> from amatl import ScrollResponse, StatusCode
    >>> resp = ScrollResponse.success(
    ...     StatusCode.SUCCESS_DEFAULT,
    ...     "text/scroll",
    ...     author="Alice",
    ...     body=b"# Hello World"
    ... )

    Parse scrolltext:

    >>> from amatl import parse_scrolltext
    >>> doc = parse_scrolltext("# Title\\n\\n=> /link Link text")
    >>> doc.title
    'Title'
"""

# Protocol - Constants
# Content - Parser
# Content - Nodes
# Content - Link Relations
from .content import (
    CodeBlock,
    Heading,
    Link,
    LinkRelation,
    LinkRelationType,
    LinkSentiment,
    ListItem,
    Paragraph,
    Quote,
    ScrolltextDocument,
    ScrolltextParser,
    ThematicBreak,
    parse_scrolltext,
)

# Protocol - Core types
# Protocol - Helper functions
from .protocol import (
    CRLF,
    DEFAULT_PORT,
    MAX_REQUEST_SIZE,
    MIME_TYPE_PLAIN_TEXT,
    MIME_TYPE_SCROLLTEXT,
    REQUEST_TIMEOUT,
    LanguageTag,
    ScrollRequest,
    ScrollResponse,
    StatusCode,
    interpret_status,
    is_error,
    is_input,
    is_redirect,
    is_success,
    parse_language_list,
)

# Utils
from .utils import (
    ParsedURL,
    build_url,
    is_scroll_url,
    normalize_url,
    parse_url,
)

__version__ = "0.1.0"

__all__ = [
    # Version
    "__version__",
    # Protocol - Constants
    "CRLF",
    "DEFAULT_PORT",
    "MAX_REQUEST_SIZE",
    "MIME_TYPE_SCROLLTEXT",
    "MIME_TYPE_PLAIN_TEXT",
    "REQUEST_TIMEOUT",
    # Protocol - Core
    "ScrollRequest",
    "ScrollResponse",
    "StatusCode",
    "LanguageTag",
    "parse_language_list",
    # Protocol - Helpers
    "interpret_status",
    "is_success",
    "is_error",
    "is_redirect",
    "is_input",
    # Content - Parser
    "ScrolltextParser",
    "ScrolltextDocument",
    "parse_scrolltext",
    # Content - Nodes
    "Heading",
    "Paragraph",
    "Link",
    "CodeBlock",
    "Quote",
    "ListItem",
    "ThematicBreak",
    # Content - Link Relations
    "LinkRelation",
    "LinkRelationType",
    "LinkSentiment",
    # Utils
    "ParsedURL",
    "parse_url",
    "normalize_url",
    "build_url",
    "is_scroll_url",
]
