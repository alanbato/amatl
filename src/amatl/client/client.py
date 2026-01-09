"""High-level Scroll client API.

This module provides the main ScrollClient class for making requests
to Scroll servers with TOFU certificate verification and redirect following.
"""

from __future__ import annotations

import asyncio
import ssl
from pathlib import Path

from cryptography import x509
from tlacacoca import TOFUDatabase, create_client_context, get_certificate_fingerprint

from amatl.protocol import (
    REQUEST_TIMEOUT,
    LanguageTag,
    ScrollRequest,
    ScrollResponse,
    parse_language_list,
)
from amatl.utils.url import parse_url

from .exceptions import (
    CertificateMismatchError,
    RedirectError,
    ScrollConnectionError,
    ScrollTimeoutError,
    TLSError,
)
from .protocol import ScrollClientProtocol


class ScrollClient:
    """High-level async Scroll protocol client.

    Provides a simple async API for fetching resources from Scroll servers.
    Handles TLS connections, TOFU certificate verification, and redirect
    following automatically.

    Features:
        - Automatic TOFU (Trust-On-First-Use) certificate verification
        - Redirect following (configurable max)
        - Request timeout handling
        - Language negotiation via BCP47 tags
        - Metadata/abstract requests

    Example:
        >>> async with ScrollClient(languages=["en", "fr"]) as client:
        ...     response = await client.get("scroll://example.com/page")
        ...     print(response.body.decode())

    Attributes:
        languages: List of preferred BCP47 language tags.
        timeout: Request timeout in seconds.
        max_redirects: Maximum number of redirects to follow.
        auto_trust: Whether to auto-trust certificates on first use.
    """

    def __init__(
        self,
        languages: list[str] | None = None,
        tofu_db: TOFUDatabase | None = None,
        tofu_db_path: Path | None = None,
        timeout: float = REQUEST_TIMEOUT,
        max_redirects: int = 5,
        auto_trust: bool = True,
    ) -> None:
        """Initialize Scroll client.

        Args:
            languages: BCP47 language preferences (default: ["en"]).
            tofu_db: Pre-configured TOFUDatabase instance.
            tofu_db_path: Path to TOFU database file (ignored if tofu_db provided).
            timeout: Request timeout in seconds.
            max_redirects: Maximum number of redirects to follow.
            auto_trust: Auto-trust certificates on first use (TOFU).
        """
        # Parse and validate languages
        if languages is None:
            languages = ["en"]
        self._languages = parse_language_list(",".join(languages))

        self.timeout = timeout
        self.max_redirects = max_redirects
        self.auto_trust = auto_trust

        # Initialize TOFU database
        if tofu_db is not None:
            self._tofu_db = tofu_db
        else:
            if tofu_db_path is None:
                tofu_db_path = Path.home() / ".amatl" / "tofu.db"
            tofu_db_path.parent.mkdir(parents=True, exist_ok=True)
            self._tofu_db = TOFUDatabase(tofu_db_path)

        # Create TLS context
        # We use CERT_NONE because we handle verification ourselves via TOFU
        self._ssl_context = create_client_context(
            verify_mode=ssl.CERT_NONE,
            check_hostname=False,
        )

    @property
    def languages(self) -> tuple[LanguageTag, ...]:
        """Get the configured language preferences."""
        return self._languages

    @property
    def tofu_db(self) -> TOFUDatabase:
        """Get the TOFU database instance."""
        return self._tofu_db

    async def get(self, url: str) -> ScrollResponse:
        """Fetch a resource from a Scroll server.

        Makes a request to the given URL and returns the response.
        Automatically follows redirects up to max_redirects.

        Args:
            url: Scroll URL to fetch (e.g., "scroll://example.com/page").

        Returns:
            ScrollResponse containing status, metadata, and body.

        Raises:
            ScrollConnectionError: If connection to server fails.
            ScrollTimeoutError: If request times out.
            CertificateMismatchError: If TOFU verification fails.
            RedirectError: If too many redirects or redirect loop.
            ScrollProtocolError: If server response is invalid.
            ValueError: If URL is invalid.

        Example:
            >>> async with ScrollClient() as client:
            ...     response = await client.get("scroll://example.com/")
            ...     if response.is_success:
            ...         print(response.body.decode())
        """
        return await self._request(url, is_metadata=False)

    async def get_metadata(self, url: str) -> ScrollResponse:
        """Fetch resource metadata/abstract.

        Makes a metadata request (prefixed with +) to get the abstract
        or summary of a resource without fetching the full content.

        Args:
            url: Scroll URL to fetch metadata for.

        Returns:
            ScrollResponse containing metadata.

        Raises:
            Same exceptions as get().

        Example:
            >>> async with ScrollClient() as client:
            ...     response = await client.get_metadata("scroll://example.com/article")
            ...     print(f"Author: {response.author}")
        """
        return await self._request(url, is_metadata=True)

    async def _request(
        self,
        url: str,
        is_metadata: bool,
        redirect_count: int = 0,
        visited_urls: set[str] | None = None,
    ) -> ScrollResponse:
        """Internal: Make request with redirect following.

        Args:
            url: URL to request.
            is_metadata: Whether this is a metadata request.
            redirect_count: Current redirect depth.
            visited_urls: Set of URLs already visited (for loop detection).

        Returns:
            Final ScrollResponse after following any redirects.
        """
        if visited_urls is None:
            visited_urls = set()

        # Check for redirect loop
        if url in visited_urls:
            raise RedirectError(
                url,
                "Redirect loop detected",
                redirect_count,
            )

        # Check redirect limit
        if redirect_count >= self.max_redirects:
            raise RedirectError(
                url,
                f"Too many redirects ({redirect_count})",
                redirect_count,
            )

        visited_urls.add(url)

        # Make the actual request
        response = await self._single_request(url, is_metadata)

        # Handle redirects
        if response.is_redirect:
            redirect_url = response.redirect_url
            if not redirect_url:
                raise RedirectError(
                    url,
                    "Redirect response missing URL",
                    redirect_count,
                )
            return await self._request(
                redirect_url,
                is_metadata,
                redirect_count + 1,
                visited_urls,
            )

        return response

    async def _single_request(
        self,
        url: str,
        is_metadata: bool,
    ) -> ScrollResponse:
        """Internal: Make a single request (no redirect following).

        Args:
            url: URL to request.
            is_metadata: Whether this is a metadata request.

        Returns:
            ScrollResponse from the server.
        """
        # Parse and validate URL
        parsed = parse_url(url)

        # Build request
        request = ScrollRequest(
            url=url,
            languages=self._languages,
            is_metadata_request=is_metadata,
        )

        # Create response future
        loop = asyncio.get_running_loop()
        response_future: asyncio.Future[ScrollResponse] = loop.create_future()

        # Create protocol factory
        def protocol_factory() -> ScrollClientProtocol:
            return ScrollClientProtocol(
                request,
                response_future,
                self.timeout,
            )

        # Connect with TLS
        try:
            transport, _ = await asyncio.wait_for(
                loop.create_connection(
                    protocol_factory,
                    host=parsed.hostname,
                    port=parsed.port,
                    ssl=self._ssl_context,
                    server_hostname=parsed.hostname,
                ),
                timeout=self.timeout,
            )
        except asyncio.TimeoutError as e:
            raise ScrollTimeoutError(self.timeout, "connect") from e
        except OSError as e:
            raise ScrollConnectionError(parsed.hostname, parsed.port, e) from e

        # Verify certificate via TOFU
        try:
            await self._verify_certificate(parsed.hostname, parsed.port, transport)
        except Exception:
            transport.close()
            raise

        # Wait for response
        try:
            response = await response_future
        except Exception:
            transport.close()
            raise

        return response

    async def _verify_certificate(
        self,
        hostname: str,
        port: int,
        transport: asyncio.Transport,
    ) -> None:
        """Verify server certificate using TOFU.

        Args:
            hostname: Server hostname.
            port: Server port.
            transport: The asyncio transport with TLS connection.

        Raises:
            CertificateMismatchError: If certificate doesn't match stored one.
        """
        # Get SSL object from transport
        ssl_object = transport.get_extra_info("ssl_object")
        if ssl_object is None:
            return  # No TLS, nothing to verify

        # Get peer certificate in DER format
        cert_der = ssl_object.getpeercert(binary_form=True)
        if cert_der is None:
            return  # No certificate presented

        # Convert DER to x509.Certificate
        cert = x509.load_der_x509_certificate(cert_der)

        # Verify with TOFU database
        is_valid, reason = self._tofu_db.verify(hostname, port, cert)

        if not is_valid:
            if reason == "changed":
                # Certificate has changed - this could be an attack
                host_info = self._tofu_db.get_host_info(hostname, port)
                old_fingerprint = host_info["fingerprint"] if host_info else "unknown"
                new_fingerprint = get_certificate_fingerprint(cert)
                raise CertificateMismatchError(
                    hostname,
                    port,
                    old_fingerprint,
                    new_fingerprint,
                )
            else:
                # Other verification failure
                cause = Exception(f"Certificate verification failed: {reason}")
                raise TLSError(hostname, cause)

        if reason == "first_use" and self.auto_trust:
            # Auto-trust on first use
            self._tofu_db.trust(hostname, port, cert)

    async def __aenter__(self) -> ScrollClient:
        """Context manager entry."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object,
    ) -> None:
        """Context manager exit.

        No cleanup needed since we create new connections per request.
        """
        pass
