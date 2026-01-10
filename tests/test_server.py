"""Tests for Scroll protocol server implementation."""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from typing import Any

import pytest

from amatl.protocol import LanguageTag, ScrollRequest, ScrollResponse, StatusCode
from amatl.server import (
    CategoryRule,
    ContentCatalog,
    ContentCategory,
    LanguageNegotiator,
    MetadataExtractor,
    RequestContext,
    Router,
    ScrollServerProtocol,
    ServerConfig,
    StaticFileHandler,
    strip_frontmatter,
)

# =============================================================================
# Test Fixtures
# =============================================================================


class FakeTransport:
    """Fake asyncio.Transport for testing."""

    def __init__(self) -> None:
        self.written_data = bytearray()
        self.closed = False
        self._extra_info: dict[str, Any] = {}

    def write(self, data: bytes) -> None:
        if self.closed:
            raise RuntimeError("Transport is closed")
        self.written_data.extend(data)

    def close(self) -> None:
        self.closed = True

    def is_closing(self) -> bool:
        return self.closed

    def get_extra_info(self, name: str, default: Any = None) -> Any:
        return self._extra_info.get(name, default)

    def set_extra_info(self, name: str, value: Any) -> None:
        self._extra_info[name] = value


def make_request_context(
    client_ip: str = "127.0.0.1",
    client_port: int = 12345,
) -> RequestContext:
    """Create a test RequestContext."""
    return RequestContext(client_ip=client_ip, client_port=client_port)


# =============================================================================
# ServerConfig Tests
# =============================================================================


class TestServerConfig:
    """Tests for ServerConfig."""

    def test_default_values(self) -> None:
        """Test that defaults are set correctly."""
        config = ServerConfig()
        assert config.hostname == "localhost"
        assert config.port == 5699
        assert config.default_language == "en"
        assert config.timeout == 30.0

    def test_custom_values(self) -> None:
        """Test custom configuration values."""
        config = ServerConfig(
            hostname="example.com",
            port=8080,
            default_language="fr",
            timeout=60.0,
        )
        assert config.hostname == "example.com"
        assert config.port == 8080
        assert config.default_language == "fr"
        assert config.timeout == 60.0

    def test_validate_port_range(self) -> None:
        """Test that invalid port raises error."""
        config = ServerConfig(port=0)
        with pytest.raises(ValueError, match="Invalid port"):
            config.validate()

        config = ServerConfig(port=70000)
        with pytest.raises(ValueError, match="Invalid port"):
            config.validate()

    def test_validate_timeout(self) -> None:
        """Test that invalid timeout raises error."""
        config = ServerConfig(timeout=0)
        with pytest.raises(ValueError, match="Invalid timeout"):
            config.validate()

    def test_validate_tls_requires_both_files(self) -> None:
        """Test that TLS requires both cert and key."""
        config = ServerConfig(cert_path=Path("/fake/cert.pem"))
        with pytest.raises(ValueError, match="Both cert_path and key_path"):
            config.validate()


class TestRequestContext:
    """Tests for RequestContext."""

    def test_basic_attributes(self) -> None:
        """Test basic context attributes."""
        context = RequestContext(
            client_ip="192.168.1.1",
            client_port=54321,
        )
        assert context.client_ip == "192.168.1.1"
        assert context.client_port == 54321
        assert context.client_cert_fingerprint is None


# =============================================================================
# Metadata Extraction Tests
# =============================================================================


class TestMetadataExtractor:
    """Tests for MetadataExtractor."""

    def test_extract_frontmatter(self) -> None:
        """Test extracting metadata from YAML frontmatter."""
        content = b"""---
author: Alice
date: 2024-01-15
---
# Hello World
"""
        extractor = MetadataExtractor()
        with tempfile.NamedTemporaryFile(suffix=".scroll", delete=False) as f:
            f.write(content)
            f.flush()
            metadata = extractor.extract(Path(f.name), content)

        assert metadata.author == "Alice"
        assert "2024-01-15" in metadata.publish_date

    def test_extract_no_frontmatter(self) -> None:
        """Test extracting metadata without frontmatter."""
        content = b"# Hello World\n"
        extractor = MetadataExtractor()

        with tempfile.NamedTemporaryFile(suffix=".scroll", delete=False) as f:
            f.write(content)
            f.flush()
            metadata = extractor.extract(Path(f.name), content)

        assert metadata.author == ""
        # modification_date should be set from mtime
        assert metadata.modification_date != ""

    def test_extract_quoted_values(self) -> None:
        """Test that quoted values are unquoted."""
        content = b"""---
author: "Bob Smith"
title: 'My Post'
---
Content here
"""
        extractor = MetadataExtractor()
        with tempfile.NamedTemporaryFile(suffix=".scroll", delete=False) as f:
            f.write(content)
            f.flush()
            metadata = extractor.extract(Path(f.name), content)

        assert metadata.author == "Bob Smith"
        assert metadata.title == "My Post"


class TestStripFrontmatter:
    """Tests for strip_frontmatter function."""

    def test_strip_removes_frontmatter(self) -> None:
        """Test that frontmatter is removed."""
        content = b"""---
author: Alice
---
# Content
"""
        result = strip_frontmatter(content)
        assert b"---" not in result
        assert b"# Content" in result

    def test_strip_no_frontmatter(self) -> None:
        """Test that content without frontmatter is unchanged."""
        content = b"# Hello World\n"
        result = strip_frontmatter(content)
        assert result == content


# =============================================================================
# Content Catalog Tests
# =============================================================================


class TestContentCategory:
    """Tests for ContentCategory enum."""

    def test_to_status_code(self) -> None:
        """Test conversion to status codes."""
        assert ContentCategory.GENERAL.to_status_code() == StatusCode.SUCCESS_GENERAL
        assert (
            ContentCategory.LINGUISTICS.to_status_code()
            == StatusCode.SUCCESS_LINGUISTICS
        )
        assert ContentCategory.ARTS.to_status_code() == StatusCode.SUCCESS_ARTS
        assert ContentCategory.DEFAULT.to_status_code() == StatusCode.SUCCESS_DEFAULT

    def test_from_value(self) -> None:
        """Test creation from integer value."""
        assert ContentCategory.from_value(0) == ContentCategory.GENERAL
        assert ContentCategory.from_value(8) == ContentCategory.LINGUISTICS

    def test_from_value_invalid(self) -> None:
        """Test that invalid value raises error."""
        with pytest.raises(ValueError):
            ContentCategory.from_value(10)


class TestCategoryRule:
    """Tests for CategoryRule."""

    def test_matches_glob_pattern(self) -> None:
        """Test glob pattern matching."""
        rule = CategoryRule(pattern="/blog/**", category_value=8)
        assert rule.matches("/blog/post.scroll")
        assert rule.matches("/blog/2024/post.scroll")
        assert not rule.matches("/docs/api.scroll")

    def test_category_property(self) -> None:
        """Test category property."""
        rule = CategoryRule(pattern="/blog/**", category_value=8)
        assert rule.category == ContentCategory.LINGUISTICS


class TestContentCatalog:
    """Tests for ContentCatalog."""

    def test_categorize_with_rule(self) -> None:
        """Test categorization with matching rule."""
        catalog = ContentCatalog()
        catalog.add_rule(CategoryRule("/blog/**", 8))

        category = catalog.categorize("/blog/post.scroll")
        assert category == ContentCategory.LINGUISTICS

    def test_categorize_default(self) -> None:
        """Test categorization falls back to default."""
        catalog = ContentCatalog()

        category = catalog.categorize("/random/path.scroll")
        assert category == ContentCategory.DEFAULT

    def test_metadata_category_takes_precedence(self) -> None:
        """Test that metadata category overrides rules."""
        catalog = ContentCatalog()
        catalog.add_rule(CategoryRule("/blog/**", 8))

        # metadata_category should override the rule
        category = catalog.categorize("/blog/post.scroll", metadata_category=7)
        assert category == ContentCategory.ARTS

    def test_with_defaults(self) -> None:
        """Test catalog with default rules."""
        catalog = ContentCatalog.with_defaults()

        assert catalog.categorize("/blog/post.scroll") == ContentCategory.LINGUISTICS
        assert catalog.categorize("/docs/api.scroll") == ContentCategory.GENERAL


# =============================================================================
# Router Tests
# =============================================================================


class TestRouter:
    """Tests for Router."""

    @pytest.mark.asyncio
    async def test_route_matches_pattern(self) -> None:
        """Test that router matches patterns."""

        class TestHandler:
            async def handle(
                self, request: ScrollRequest, context: RequestContext
            ) -> ScrollResponse:
                return ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/plain")

        router = Router()
        handler = TestHandler()
        router.add_route("/blog/**", handler)

        request = ScrollRequest.from_line("scroll://example.com/blog/post en")
        context = make_request_context()
        response = await router.route(request, context)

        assert response.is_success

    @pytest.mark.asyncio
    async def test_route_priority(self) -> None:
        """Test that higher priority routes are checked first."""

        class HighPriorityHandler:
            async def handle(
                self, request: ScrollRequest, context: RequestContext
            ) -> ScrollResponse:
                return ScrollResponse.success(
                    StatusCode.SUCCESS_GENERAL, "text/plain", body=b"high"
                )

        class LowPriorityHandler:
            async def handle(
                self, request: ScrollRequest, context: RequestContext
            ) -> ScrollResponse:
                return ScrollResponse.success(
                    StatusCode.SUCCESS_DEFAULT, "text/plain", body=b"low"
                )

        router = Router()
        router.add_route("/**", LowPriorityHandler(), priority=-10)
        router.add_route("/api/**", HighPriorityHandler(), priority=10)

        request = ScrollRequest.from_line("scroll://example.com/api/test en")
        context = make_request_context()
        response = await router.route(request, context)

        assert response.body == b"high"

    @pytest.mark.asyncio
    async def test_route_no_match_returns_404(self) -> None:
        """Test that unmatched routes return 404."""
        router = Router()

        request = ScrollRequest.from_line("scroll://example.com/unknown en")
        context = make_request_context()
        response = await router.route(request, context)

        assert response.status == StatusCode.NOT_FOUND


# =============================================================================
# Language Negotiation Tests
# =============================================================================


class TestLanguageNegotiator:
    """Tests for LanguageNegotiator."""

    def test_resolve_suffix_pattern(self) -> None:
        """Test resolution with suffix pattern (page.en.scroll)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "page.en.scroll").write_text("English content")
            (root / "page.fr.scroll").write_text("French content")

            negotiator = LanguageNegotiator(default_language="en")
            result = negotiator.resolve(
                root,
                "/page",
                (LanguageTag.from_bcp47("fr"), LanguageTag.from_bcp47("en")),
            )

            assert result is not None
            assert result.language == "fr"
            assert result.path.name == "page.fr.scroll"

    def test_resolve_directory_pattern(self) -> None:
        """Test resolution with directory pattern (/en/page.scroll)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "en").mkdir()
            (root / "de").mkdir()
            (root / "en" / "page.scroll").write_text("English content")
            (root / "de" / "page.scroll").write_text("German content")

            negotiator = LanguageNegotiator(default_language="en")
            result = negotiator.resolve(
                root,
                "/page",
                (LanguageTag.from_bcp47("de"),),
            )

            assert result is not None
            assert result.language == "de"

    def test_resolve_fallback_to_default(self) -> None:
        """Test fallback to default language."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "page.en.scroll").write_text("English content")

            negotiator = LanguageNegotiator(default_language="en")
            result = negotiator.resolve(
                root,
                "/page",
                (LanguageTag.from_bcp47("fr"),),  # French not available
            )

            assert result is not None
            assert result.language == "en"

    def test_resolve_not_found(self) -> None:
        """Test that non-existent file returns None."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            negotiator = LanguageNegotiator()
            result = negotiator.resolve(
                root,
                "/nonexistent",
                (LanguageTag.from_bcp47("en"),),
            )

            assert result is None


# =============================================================================
# Static File Handler Tests
# =============================================================================


class TestStaticFileHandler:
    """Tests for StaticFileHandler."""

    @pytest.mark.asyncio
    async def test_serve_simple_file(self) -> None:
        """Test serving a simple file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "page.scroll").write_text("# Hello World")

            handler = StaticFileHandler(document_root=root)
            request = ScrollRequest.from_line("scroll://example.com/page en")
            context = make_request_context()

            response = await handler.handle(request, context)

            assert response.is_success
            assert b"# Hello World" in response.body
            assert response.mime_type == "text/scroll"

    @pytest.mark.asyncio
    async def test_serve_with_language_negotiation(self) -> None:
        """Test serving file with language negotiation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "page.en.scroll").write_text("English")
            (root / "page.fr.scroll").write_text("French")

            handler = StaticFileHandler(document_root=root)
            request = ScrollRequest.from_line("scroll://example.com/page fr,en")
            context = make_request_context()

            response = await handler.handle(request, context)

            assert response.is_success
            assert b"French" in response.body
            # Check language is in MIME type
            assert "lang=fr" in response.meta

    @pytest.mark.asyncio
    async def test_serve_not_found(self) -> None:
        """Test 404 for missing file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            handler = StaticFileHandler(document_root=root)
            request = ScrollRequest.from_line("scroll://example.com/missing en")
            context = make_request_context()

            response = await handler.handle(request, context)

            assert response.status == StatusCode.NOT_FOUND

    @pytest.mark.asyncio
    async def test_path_traversal_protection(self) -> None:
        """Test that path traversal is blocked."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "page.scroll").write_text("Content")

            handler = StaticFileHandler(document_root=root)
            request = ScrollRequest.from_line("scroll://example.com/../etc/passwd en")
            context = make_request_context()

            response = await handler.handle(request, context)

            assert response.status == StatusCode.BAD_REQUEST

    @pytest.mark.asyncio
    async def test_strip_frontmatter_from_response(self) -> None:
        """Test that frontmatter is stripped from response body."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "page.scroll").write_text("""---
author: Alice
---
# Content""")

            handler = StaticFileHandler(
                document_root=root, strip_frontmatter_from_response=True
            )
            request = ScrollRequest.from_line("scroll://example.com/page en")
            context = make_request_context()

            response = await handler.handle(request, context)

            assert response.is_success
            assert b"---" not in response.body
            assert b"# Content" in response.body
            assert response.author == "Alice"

    @pytest.mark.asyncio
    async def test_udc_category_from_path(self) -> None:
        """Test UDC category detection from path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            blog_dir = root / "blog"
            blog_dir.mkdir()
            (blog_dir / "post.scroll").write_text("# Blog Post")

            handler = StaticFileHandler(document_root=root)
            request = ScrollRequest.from_line("scroll://example.com/blog/post en")
            context = make_request_context()

            response = await handler.handle(request, context)

            # Blog should be categorized as linguistics (28)
            assert response.status == StatusCode.SUCCESS_LINGUISTICS


# =============================================================================
# Protocol Tests
# =============================================================================


class TestScrollServerProtocol:
    """Tests for ScrollServerProtocol."""

    @pytest.mark.asyncio
    async def test_parses_request_and_invokes_handler(self) -> None:
        """Test that request is parsed and handler invoked."""
        handler_called = False
        received_request: ScrollRequest | None = None

        async def handler(
            request: ScrollRequest, context: RequestContext
        ) -> ScrollResponse:
            nonlocal handler_called, received_request
            handler_called = True
            received_request = request
            return ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/plain")

        protocol = ScrollServerProtocol(request_handler=handler, timeout=30.0)

        transport = FakeTransport()
        transport.set_extra_info("peername", ("127.0.0.1", 12345))
        protocol.connection_made(transport)

        # Send request
        protocol.data_received(b"scroll://example.com/page en\r\n")

        # Wait for async handler to complete
        await asyncio.sleep(0.1)

        assert handler_called
        assert received_request is not None
        assert received_request.url == "scroll://example.com/page"
        assert transport.closed

    @pytest.mark.asyncio
    async def test_sends_response(self) -> None:
        """Test that response is sent."""

        async def handler(
            request: ScrollRequest, context: RequestContext
        ) -> ScrollResponse:
            return ScrollResponse.success(
                StatusCode.SUCCESS_DEFAULT, "text/scroll", body=b"Hello"
            )

        protocol = ScrollServerProtocol(request_handler=handler)

        transport = FakeTransport()
        transport.set_extra_info("peername", ("127.0.0.1", 12345))
        protocol.connection_made(transport)
        protocol.data_received(b"scroll://example.com/page en\r\n")

        await asyncio.sleep(0.1)

        # Check response was written
        assert b"24 text/scroll" in transport.written_data
        assert b"Hello" in transport.written_data

    @pytest.mark.asyncio
    async def test_bad_request_on_invalid_input(self) -> None:
        """Test that invalid request returns bad request."""

        async def handler(
            request: ScrollRequest, context: RequestContext
        ) -> ScrollResponse:
            return ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/plain")

        protocol = ScrollServerProtocol(request_handler=handler)

        transport = FakeTransport()
        transport.set_extra_info("peername", ("127.0.0.1", 12345))
        protocol.connection_made(transport)

        # Send invalid request (no languages)
        protocol.data_received(b"scroll://example.com/page\r\n")

        await asyncio.sleep(0.1)

        assert b"59" in transport.written_data  # BAD_REQUEST status

    @pytest.mark.asyncio
    async def test_request_too_long(self) -> None:
        """Test that too-long request is rejected."""

        async def handler(
            request: ScrollRequest, context: RequestContext
        ) -> ScrollResponse:
            return ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/plain")

        protocol = ScrollServerProtocol(request_handler=handler, max_request_size=50)

        transport = FakeTransport()
        transport.set_extra_info("peername", ("127.0.0.1", 12345))
        protocol.connection_made(transport)

        # Send request longer than max_request_size
        long_path = "a" * 100
        protocol.data_received(f"scroll://example.com/{long_path} en\r\n".encode())

        await asyncio.sleep(0.1)

        assert b"59" in transport.written_data  # Request too long

    @pytest.mark.asyncio
    async def test_timeout_handling(self) -> None:
        """Test that timeout sends error response."""

        async def handler(
            request: ScrollRequest, context: RequestContext
        ) -> ScrollResponse:
            return ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/plain")

        protocol = ScrollServerProtocol(request_handler=handler, timeout=0.05)

        transport = FakeTransport()
        transport.set_extra_info("peername", ("127.0.0.1", 12345))
        protocol.connection_made(transport)

        # Don't send complete request, wait for timeout
        protocol.data_received(b"scroll://example.com/page")  # No CRLF

        await asyncio.sleep(0.1)

        assert b"40" in transport.written_data  # TEMPORARY_FAILURE (timeout)

    @pytest.mark.asyncio
    async def test_extracts_client_info(self) -> None:
        """Test that client info is extracted from transport."""
        received_context: RequestContext | None = None

        async def handler(
            request: ScrollRequest, context: RequestContext
        ) -> ScrollResponse:
            nonlocal received_context
            received_context = context
            return ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/plain")

        protocol = ScrollServerProtocol(request_handler=handler)

        transport = FakeTransport()
        transport.set_extra_info("peername", ("192.168.1.100", 54321))
        protocol.connection_made(transport)
        protocol.data_received(b"scroll://example.com/page en\r\n")

        await asyncio.sleep(0.1)

        assert received_context is not None
        assert received_context.client_ip == "192.168.1.100"
        assert received_context.client_port == 54321
