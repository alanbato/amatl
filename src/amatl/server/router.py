"""URL routing and language negotiation for Scroll server.

This module provides glob-based URL routing and BCP47 language
negotiation for content serving.
"""

from __future__ import annotations

from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from amatl.protocol import LanguageTag, ScrollRequest, ScrollResponse

if TYPE_CHECKING:
    from .config import RequestContext


class RequestHandler(Protocol):
    """Protocol for request handlers.

    Handlers receive a request and context, and return a response.
    All handlers must be async.

    Examples:
        >>> class MyHandler:
        ...     async def handle(
        ...         self, request: ScrollRequest, context: RequestContext
        ...     ) -> ScrollResponse:
        ...         return ScrollResponse.success(...)
    """

    async def handle(
        self, request: ScrollRequest, context: RequestContext
    ) -> ScrollResponse:
        """Handle a request.

        Args:
            request: The incoming ScrollRequest.
            context: Request context with connection metadata.

        Returns:
            ScrollResponse to send back to the client.
        """
        ...


@dataclass
class Route:
    """Route definition with pattern and handler.

    Routes are matched against URL paths using glob patterns.
    Higher priority routes are checked first.

    Attributes:
        pattern: Glob pattern (e.g., "/blog/**", "/*.scroll").
        handler: Handler to invoke when pattern matches.
        priority: Higher priority routes are checked first.

    Examples:
        >>> route = Route("/blog/**", my_handler, priority=10)
    """

    pattern: str
    handler: RequestHandler
    priority: int = 0


class Router:
    """Path-based URL router with glob patterns.

    Routes requests to handlers based on URL path patterns.
    Patterns are checked in priority order (highest first).

    Examples:
        >>> router = Router()
        >>> router.add_route("/blog/**", blog_handler)
        >>> router.add_route("/**", static_handler, priority=-10)
        >>> response = await router.route(request, context)
    """

    def __init__(self, default_handler: RequestHandler | None = None) -> None:
        """Initialize router.

        Args:
            default_handler: Handler to use when no route matches.
        """
        self._routes: list[Route] = []
        self._default_handler = default_handler

    def add_route(
        self, pattern: str, handler: RequestHandler, priority: int = 0
    ) -> None:
        """Add a route with glob pattern.

        Routes are sorted by priority (descending). The first matching
        route wins.

        Args:
            pattern: Glob pattern for URL paths.
            handler: Handler to invoke when pattern matches.
            priority: Higher values are checked first.

        Examples:
            >>> router = Router()
            >>> router.add_route("/api/**", api_handler, priority=10)
            >>> router.add_route("/**", static_handler, priority=-10)
        """
        route = Route(pattern, handler, priority)
        self._routes.append(route)
        self._routes.sort(key=lambda r: r.priority, reverse=True)

    def set_default_handler(self, handler: RequestHandler) -> None:
        """Set the default handler for unmatched routes.

        Args:
            handler: Handler to use when no route matches.
        """
        self._default_handler = handler

    async def route(
        self, request: ScrollRequest, context: RequestContext
    ) -> ScrollResponse:
        """Route a request to the appropriate handler.

        Checks routes in priority order. Returns 404 if no route
        matches and no default handler is set.

        Args:
            request: The incoming request.
            context: Request context.

        Returns:
            Response from the matched handler.

        Examples:
            >>> response = await router.route(request, context)
        """
        path = self._extract_path(request.url)

        for route in self._routes:
            if fnmatch(path, route.pattern):
                return await route.handler.handle(request, context)

        # No match, use default handler or return 404
        if self._default_handler:
            return await self._default_handler.handle(request, context)

        return ScrollResponse.not_found()

    def _extract_path(self, url: str) -> str:
        """Extract path from URL.

        Args:
            url: Full URL (scroll://host/path).

        Returns:
            Path portion of URL, starting with /.
        """
        # Import here to avoid circular dependency
        from .handler import extract_path_from_url

        return extract_path_from_url(url)


class LanguageNegotiator:
    """BCP47 language negotiation with file system support.

    Finds the best matching content file based on requested languages.
    Supports both suffix patterns (page.en.scroll) and directory
    patterns (/en/page.scroll).

    Examples:
        >>> negotiator = LanguageNegotiator(default_language="en")
        >>> resolved = negotiator.resolve(
        ...     Path("/var/www"),
        ...     "/page",
        ...     [LanguageTag.from_bcp47("fr"), LanguageTag.from_bcp47("en")],
        ... )
    """

    def __init__(
        self,
        default_language: str = "en",
        default_extension: str = ".scroll",
    ) -> None:
        """Initialize negotiator.

        Args:
            default_language: Fallback language if no match found.
            default_extension: Default file extension.
        """
        self.default_language = default_language
        self.default_extension = default_extension

    def resolve(
        self,
        document_root: Path,
        url_path: str,
        languages: tuple[LanguageTag, ...],
    ) -> ResolvedFile | None:
        """Resolve URL path to a file with language negotiation.

        Tries to find a file matching one of the requested languages.
        Falls back to default language if no match found.

        Search order for each language:
        1. Suffix pattern: page.lang.scroll
        2. Directory pattern: /lang/page.scroll
        3. Original path: page.scroll

        Args:
            document_root: Root directory for files.
            url_path: URL path (e.g., "/page" or "/page.scroll").
            languages: Tuple of requested language tags.

        Returns:
            ResolvedFile with path and language, or None if not found.

        Examples:
            >>> negotiator = LanguageNegotiator()
            >>> result = negotiator.resolve(
            ...     Path("/var/www"),
            ...     "/blog/post",
            ...     (LanguageTag.from_bcp47("fr"),),
            ... )
        """
        # Clean up path
        url_path = url_path.lstrip("/")

        # Check if path already has extension
        has_extension = "." in Path(url_path).name

        # Try each requested language in order
        for lang_tag in languages:
            lang = lang_tag.language

            # Try suffix pattern: page.lang.scroll
            if has_extension:
                # path.scroll -> path.lang.scroll
                base, ext = self._split_extension(url_path)
                suffix_path = document_root / f"{base}.{lang}{ext}"
            else:
                # path -> path.lang.scroll
                filename = f"{url_path}.{lang}{self.default_extension}"
                suffix_path = document_root / filename

            if suffix_path.is_file():
                return ResolvedFile(suffix_path, lang)

            # Try directory pattern: /lang/page.scroll
            if has_extension:
                dir_path = document_root / lang / url_path
            else:
                dir_path = document_root / lang / f"{url_path}{self.default_extension}"

            if dir_path.is_file():
                return ResolvedFile(dir_path, lang)

        # Try default language
        default_lang = self.default_language

        # Suffix pattern with default language
        if has_extension:
            base, ext = self._split_extension(url_path)
            suffix_path = document_root / f"{base}.{default_lang}{ext}"
        else:
            filename = f"{url_path}.{default_lang}{self.default_extension}"
            suffix_path = document_root / filename

        if suffix_path.is_file():
            return ResolvedFile(suffix_path, default_lang)

        # Directory pattern with default language
        if has_extension:
            dir_path = document_root / default_lang / url_path
        else:
            filename = f"{url_path}{self.default_extension}"
            dir_path = document_root / default_lang / filename

        if dir_path.is_file():
            return ResolvedFile(dir_path, default_lang)

        # Try without language suffix
        if has_extension:
            plain_path = document_root / url_path
        else:
            plain_path = document_root / f"{url_path}{self.default_extension}"

        if plain_path.is_file():
            return ResolvedFile(plain_path, None)

        # Also try exact path for non-.scroll files
        exact_path = document_root / url_path
        if exact_path.is_file():
            return ResolvedFile(exact_path, None)

        return None

    def _split_extension(self, path: str) -> tuple[str, str]:
        """Split path into base and extension.

        Args:
            path: File path.

        Returns:
            Tuple of (base, extension) including the dot.
        """
        p = Path(path)
        return str(p.with_suffix("")), p.suffix


@dataclass
class ResolvedFile:
    """Result of language negotiation.

    Attributes:
        path: Resolved file path.
        language: Matched language code, or None if no language variant.
    """

    path: Path
    language: str | None = None
