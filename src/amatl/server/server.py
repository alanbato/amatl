"""High-level Scroll server implementation.

This module provides the main ScrollServer class for running a
Scroll protocol server.
"""

from __future__ import annotations

import asyncio
import logging
import ssl
from typing import TYPE_CHECKING

from tlacacoca import create_server_context

from amatl.protocol import ScrollRequest, ScrollResponse, StatusCode

from .catalog import ContentCatalog
from .config import RequestContext, ServerConfig
from .handler import StaticFileHandler
from .protocol import ScrollServerProtocol
from .router import Router

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class ScrollServer:
    """High-level Scroll protocol server.

    Provides a complete server implementation with:
    - TLS support via tlacacoca
    - Configurable routing
    - Static file serving with language negotiation
    - UDC content categorization

    Examples:
        >>> config = ServerConfig(
        ...     hostname="example.com",
        ...     port=5699,
        ...     cert_path=Path("cert.pem"),
        ...     key_path=Path("key.pem"),
        ...     document_root=Path("./public"),
        ... )
        >>> server = ScrollServer(config)
        >>> await server.serve_forever()

        Using context manager:

        >>> async with ScrollServer(config) as server:
        ...     await server.serve_forever()

    Attributes:
        config: Server configuration.
        router: URL router for request handling.
    """

    def __init__(
        self,
        config: ServerConfig,
        router: Router | None = None,
    ) -> None:
        """Initialize server.

        Args:
            config: Server configuration.
            router: Optional custom router. If not provided, a default
                    router with StaticFileHandler is created.
        """
        self.config = config
        self._server: asyncio.Server | None = None
        self._ssl_context: ssl.SSLContext | None = None

        # Create router
        if router is not None:
            self.router = router
        else:
            self.router = self._create_default_router()

    def _create_default_router(self) -> Router:
        """Create default router with static file handler.

        Returns:
            Router configured for static file serving.
        """
        # Create content catalog with user rules
        catalog = ContentCatalog.with_defaults()
        for rule in self.config.category_rules:
            catalog.add_rule(rule)

        # Create static file handler
        handler = StaticFileHandler(
            document_root=self.config.document_root,
            default_language=self.config.default_language,
            catalog=catalog,
        )

        # Create router with catch-all route
        router = Router()
        router.add_route("/**", handler, priority=-100)

        return router

    def _create_ssl_context(self) -> ssl.SSLContext | None:
        """Create TLS context for server.

        Returns:
            SSL context or None if no TLS configured.
        """
        if self.config.cert_path is None or self.config.key_path is None:
            return None

        return create_server_context(
            certfile=str(self.config.cert_path),
            keyfile=str(self.config.key_path),
        )

    def _protocol_factory(self) -> ScrollServerProtocol:
        """Create protocol instance for new connection.

        Returns:
            New ScrollServerProtocol instance.
        """
        return ScrollServerProtocol(
            request_handler=self._handle_request,
            timeout=self.config.timeout,
            max_request_size=self.config.max_request_size,
        )

    async def _handle_request(
        self, request: ScrollRequest, context: RequestContext
    ) -> ScrollResponse:
        """Handle a request through the router.

        Args:
            request: The incoming request.
            context: Request context.

        Returns:
            Response from handler.
        """
        try:
            return await self.router.route(request, context)
        except Exception as e:
            logger.exception("Error handling request %s: %s", request.url, e)
            return ScrollResponse.error(
                StatusCode.TEMPORARY_FAILURE, "Internal server error"
            )

    async def start(self) -> None:
        """Start the server.

        Creates TLS context and starts listening for connections.

        Raises:
            ValueError: If configuration is invalid.
            OSError: If port is already in use.
        """
        # Validate configuration
        self.config.validate()

        # Create SSL context
        self._ssl_context = self._create_ssl_context()

        # Start asyncio server
        loop = asyncio.get_running_loop()
        self._server = await loop.create_server(
            self._protocol_factory,
            host=self.config.hostname,
            port=self.config.port,
            ssl=self._ssl_context,
        )

        logger.info(
            "Scroll server listening on %s:%d",
            self.config.hostname,
            self.config.port,
        )

    async def stop(self) -> None:
        """Stop the server.

        Closes the server and waits for connections to finish.
        """
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            self._server = None
            logger.info("Scroll server stopped")

    async def serve_forever(self) -> None:
        """Start server and run until interrupted.

        Blocks until the server is stopped (e.g., by KeyboardInterrupt).

        Examples:
            >>> server = ScrollServer(config)
            >>> try:
            ...     await server.serve_forever()
            ... except KeyboardInterrupt:
            ...     pass
        """
        await self.start()

        try:
            if self._server:
                await self._server.serve_forever()
        finally:
            await self.stop()

    @property
    def is_serving(self) -> bool:
        """Check if server is currently running.

        Returns:
            True if server is listening for connections.
        """
        return self._server is not None and self._server.is_serving()

    async def __aenter__(self) -> ScrollServer:
        """Enter async context manager.

        Returns:
            Self.
        """
        await self.start()
        return self

    async def __aexit__(self, *args) -> None:
        """Exit async context manager."""
        await self.stop()


async def run_server(config: ServerConfig) -> None:
    """Convenience function to run a server.

    Args:
        config: Server configuration.

    Examples:
        >>> config = ServerConfig.from_toml(Path("server.toml"))
        >>> await run_server(config)
    """
    server = ScrollServer(config)
    await server.serve_forever()
