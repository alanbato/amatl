"""Scroll protocol server implementation.

This module provides a complete Scroll protocol server with:
- TLS support via tlacacoca
- Static file serving with language negotiation
- UDC-based content categorization
- Configurable routing

Examples:
    Basic server usage:

    >>> from amatl.server import ScrollServer, ServerConfig
    >>> config = ServerConfig(
    ...     hostname="example.com",
    ...     port=5699,
    ...     cert_path=Path("cert.pem"),
    ...     key_path=Path("key.pem"),
    ...     document_root=Path("./public"),
    ... )
    >>> server = ScrollServer(config)
    >>> await server.serve_forever()

    With custom routing:

    >>> from amatl.server import Router, StaticFileHandler
    >>> router = Router()
    >>> router.add_route("/api/**", api_handler, priority=10)
    >>> router.add_route("/**", static_handler, priority=-10)
    >>> server = ScrollServer(config, router=router)

    Using config file:

    >>> config = ServerConfig.from_toml(Path("server.toml"))
    >>> server = ScrollServer(config)
"""

from .catalog import CategoryRule, ContentCatalog, ContentCategory
from .config import RequestContext, ServerConfig
from .handler import (
    NotFoundHandler,
    StaticFileHandler,
    extract_path_from_url,
    safe_path,
)
from .metadata import Metadata, MetadataExtractor, strip_frontmatter
from .protocol import ScrollServerProtocol
from .router import LanguageNegotiator, RequestHandler, ResolvedFile, Route, Router
from .server import ScrollServer, run_server

__all__ = [
    # Server
    "ScrollServer",
    "run_server",
    # Configuration
    "ServerConfig",
    "RequestContext",
    # Router
    "Router",
    "Route",
    "RequestHandler",
    "LanguageNegotiator",
    "ResolvedFile",
    # Handlers
    "StaticFileHandler",
    "NotFoundHandler",
    "safe_path",
    "extract_path_from_url",
    # Content categorization
    "ContentCatalog",
    "ContentCategory",
    "CategoryRule",
    # Metadata
    "Metadata",
    "MetadataExtractor",
    "strip_frontmatter",
    # Protocol
    "ScrollServerProtocol",
]
