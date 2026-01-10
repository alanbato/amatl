"""Request handlers for Scroll server.

This module provides handlers for serving content, including
static file handling with language negotiation and metadata extraction.
"""

from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import TYPE_CHECKING

from amatl.protocol import ScrollRequest, ScrollResponse, StatusCode

from .catalog import ContentCatalog
from .metadata import MetadataExtractor, strip_frontmatter
from .router import LanguageNegotiator

if TYPE_CHECKING:
    from .config import RequestContext


def extract_path_from_url(url: str) -> str:
    """Extract path from URL.

    Args:
        url: Full URL (scroll://host/path).

    Returns:
        Path portion of URL, starting with /.

    Examples:
        >>> extract_path_from_url("scroll://example.com/page")
        '/page'
        >>> extract_path_from_url("scroll://example.com/")
        '/'
    """
    # Remove scheme
    if "://" in url:
        url = url.split("://", 1)[1]

    # Remove host
    if "/" in url:
        return "/" + url.split("/", 1)[1]
    return "/"


def safe_path(document_root: Path, requested_path: str) -> Path | None:
    """Resolve path safely within document root.

    Prevents path traversal attacks by ensuring the resolved path
    is within the document root.

    Args:
        document_root: Root directory for files.
        requested_path: Requested path from URL.

    Returns:
        Resolved path if safe, None if path traversal attempted.

    Examples:
        >>> root = Path("/var/www")
        >>> safe_path(root, "/page.scroll")
        PosixPath('/var/www/page.scroll')
        >>> safe_path(root, "/../etc/passwd")
        None
    """
    # Remove leading slashes
    requested_path = requested_path.lstrip("/")

    # Resolve the full path
    resolved = (document_root / requested_path).resolve()

    # Ensure it's within document root
    try:
        resolved.relative_to(document_root.resolve())
        return resolved
    except ValueError:
        return None


class StaticFileHandler:
    """Serve static files with language negotiation.

    Handles static file requests with:
    - Language negotiation (suffix and directory patterns)
    - Metadata extraction (YAML frontmatter)
    - UDC content categorization
    - Path traversal protection

    Examples:
        >>> handler = StaticFileHandler(
        ...     document_root=Path("/var/www"),
        ...     default_language="en",
        ... )
        >>> response = await handler.handle(request, context)
    """

    def __init__(
        self,
        document_root: Path,
        default_language: str = "en",
        catalog: ContentCatalog | None = None,
        strip_frontmatter_from_response: bool = True,
    ) -> None:
        """Initialize static file handler.

        Args:
            document_root: Root directory for serving files.
            default_language: Default language for content negotiation.
            catalog: Content catalog for UDC categorization.
            strip_frontmatter_from_response: Remove frontmatter from body.
        """
        self.document_root = document_root.resolve()
        self.default_language = default_language
        self.catalog = catalog or ContentCatalog.with_defaults()
        self.strip_frontmatter = strip_frontmatter_from_response

        self._negotiator = LanguageNegotiator(default_language=default_language)
        self._metadata_extractor = MetadataExtractor()

    async def handle(
        self, request: ScrollRequest, context: RequestContext
    ) -> ScrollResponse:
        """Handle a static file request.

        Args:
            request: The incoming request.
            context: Request context.

        Returns:
            Response with file content or error.
        """
        # Extract path from URL
        url_path = self._extract_path(request.url)

        # Validate path is safe
        if not self._is_safe_path(url_path):
            return ScrollResponse.bad_request("Invalid path")

        # Resolve file with language negotiation
        resolved = self._negotiator.resolve(
            self.document_root,
            url_path,
            request.languages,
        )

        if resolved is None:
            return ScrollResponse.not_found(f"File not found: {url_path}")

        # Verify resolved path is within document root (extra safety)
        if not self._is_path_within_root(resolved.path):
            return ScrollResponse.bad_request("Invalid path")

        # Check if it's a directory
        if resolved.path.is_dir():
            return ScrollResponse.not_found(f"Not a file: {url_path}")

        # Read file content
        try:
            content = resolved.path.read_bytes()
        except PermissionError:
            return ScrollResponse.error(
                StatusCode.PERMANENT_FAILURE, "Permission denied"
            )
        except OSError as e:
            return ScrollResponse.error(
                StatusCode.TEMPORARY_FAILURE, f"Read error: {e}"
            )

        # Extract metadata
        metadata = self._metadata_extractor.extract(resolved.path, content)

        # Determine content category
        category = self.catalog.categorize(url_path, metadata.category)
        status = category.to_status_code()

        # Detect MIME type
        mime_type = self._detect_mime_type(resolved.path, resolved.language)

        # Optionally strip frontmatter from body
        body = content
        if self.strip_frontmatter and mime_type.startswith("text/"):
            body = strip_frontmatter(content)

        # Metadata requests return headers only, no body
        if request.is_metadata_request:
            body = b""

        return ScrollResponse.success(
            status=status,
            mime_type=mime_type,
            author=metadata.author,
            publish_date=metadata.publish_date,
            modification_date=metadata.modification_date,
            body=body,
        )

    def _extract_path(self, url: str) -> str:
        """Extract path from URL.

        Args:
            url: Full URL (scroll://host/path).

        Returns:
            Path portion of URL.
        """
        return extract_path_from_url(url)

    def _is_safe_path(self, path: str) -> bool:
        """Check if path is safe (no traversal attempts).

        Args:
            path: URL path to check.

        Returns:
            True if path is safe.
        """
        # Basic checks before full resolution
        if ".." in path:
            return False

        # Reject null bytes
        if "\x00" in path:
            return False

        return True

    def _is_path_within_root(self, path: Path) -> bool:
        """Check if resolved path is within document root.

        Args:
            path: Resolved file path.

        Returns:
            True if path is within document root.
        """
        try:
            path.resolve().relative_to(self.document_root)
            return True
        except ValueError:
            return False

    def _detect_mime_type(self, path: Path, language: str | None = None) -> str:
        """Detect MIME type for a file.

        Args:
            path: File path.
            language: Optional language to include in MIME type.

        Returns:
            MIME type string, optionally with language parameter.
        """
        # Check for .scroll files
        if path.suffix == ".scroll":
            mime_type = "text/scroll"
        else:
            # Use mimetypes library
            mime_type, _ = mimetypes.guess_type(str(path))
            if mime_type is None:
                mime_type = "application/octet-stream"

        # Add language parameter for text types
        if language and mime_type.startswith("text/"):
            mime_type = f"{mime_type}; lang={language}"

        return mime_type


class NotFoundHandler:
    """Handler that always returns 404 Not Found.

    Useful as a default handler for the router.

    Examples:
        >>> handler = NotFoundHandler()
        >>> response = await handler.handle(request, context)
        >>> response.status
        <StatusCode.NOT_FOUND: 51>
    """

    async def handle(
        self, request: ScrollRequest, context: RequestContext
    ) -> ScrollResponse:
        """Return 404 Not Found response.

        Args:
            request: The incoming request.
            context: Request context.

        Returns:
            NOT_FOUND response.
        """
        return ScrollResponse.not_found()
