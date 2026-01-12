"""Tests for Scroll Protocol Compliance Gaps.

This module tests the 8 gaps identified in MISSING_GAPS.md:
- Gap 1: BOM Rejection
- Gap 2: URI Parameters Rejection
- Gap 3: Nested Lists
- Gap 4: Ordered Lists
- Gap 5: Inline Markup
- Gap 6: Linetype Escaping
- Gap 7: Zero-Width Space Handling
- Gap 8: ISO8601 Date Validation
"""

import asyncio

import pytest

from amatl.content.scrolltext import (
    ListItem,
    Paragraph,
    ScrolltextParser,
    parse_inline,
    parse_scrolltext,
)
from amatl.protocol import ScrollRequest, ScrollResponse, StatusCode
from amatl.server import RequestContext, ScrollServerProtocol
from amatl.utils.url import parse_url

# =============================================================================
# Test Fixtures
# =============================================================================


class FakeTransport:
    """Fake asyncio.Transport for testing."""

    def __init__(self) -> None:
        self.written_data = bytearray()
        self.closed = False
        self._extra_info: dict = {}

    def write(self, data: bytes) -> None:
        if self.closed:
            raise RuntimeError("Transport is closed")
        self.written_data.extend(data)

    def close(self) -> None:
        self.closed = True

    def is_closing(self) -> bool:
        return self.closed

    def get_extra_info(self, name: str, default=None):
        return self._extra_info.get(name, default)

    def set_extra_info(self, name: str, value) -> None:
        self._extra_info[name] = value


# =============================================================================
# Gap 1: BOM Rejection Tests
# =============================================================================


class TestBOMRejection:
    """Tests for Gap 1: BOM Rejection."""

    @pytest.mark.asyncio
    async def test_server_rejects_request_with_bom(self) -> None:
        """Test that server rejects requests starting with UTF-8 BOM."""

        async def handler(
            request: ScrollRequest, context: RequestContext
        ) -> ScrollResponse:
            return ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/plain")

        protocol = ScrollServerProtocol(request_handler=handler)
        transport = FakeTransport()
        transport.set_extra_info("peername", ("127.0.0.1", 12345))
        protocol.connection_made(transport)

        # Send request with UTF-8 BOM prefix
        bom = b"\xef\xbb\xbf"
        protocol.data_received(bom + b"scroll://example.com/page en\r\n")

        await asyncio.sleep(0.1)

        # Should return 59 Bad Request
        assert b"59" in transport.written_data
        assert b"BOM" in transport.written_data

    @pytest.mark.asyncio
    async def test_server_accepts_request_without_bom(self) -> None:
        """Test that server accepts normal requests without BOM."""

        async def handler(
            request: ScrollRequest, context: RequestContext
        ) -> ScrollResponse:
            return ScrollResponse.success(StatusCode.SUCCESS_DEFAULT, "text/plain")

        protocol = ScrollServerProtocol(request_handler=handler)
        transport = FakeTransport()
        transport.set_extra_info("peername", ("127.0.0.1", 12345))
        protocol.connection_made(transport)

        # Send normal request without BOM
        protocol.data_received(b"scroll://example.com/page en\r\n")

        await asyncio.sleep(0.1)

        # Should succeed with 2x status
        assert b"24" in transport.written_data or b"20" in transport.written_data


# =============================================================================
# Gap 2: URI Parameters Rejection Tests
# =============================================================================


class TestURIParametersRejection:
    """Tests for Gap 2: URI Parameters Rejection."""

    def test_parse_url_rejects_uri_parameters(self) -> None:
        """Test that parse_url rejects URLs with URI parameters (semicolons)."""
        with pytest.raises(ValueError, match="URI parameters"):
            parse_url("scroll://example.com/page;param=value")

        with pytest.raises(ValueError, match="URI parameters"):
            parse_url("scroll://example.com/path;something")

    def test_parse_url_accepts_query_strings(self) -> None:
        """Test that parse_url still accepts query strings."""
        # Query strings (?) are allowed, only params (;) are rejected
        parsed = parse_url("scroll://example.com/page?query=value")
        assert parsed.query == "query=value"

    def test_parse_url_validation_code_exists(self) -> None:
        """Test that URI parameter validation code is in place."""
        # This test verifies the validation exists by checking the source
        import inspect

        from amatl.utils.url import parse_url

        source = inspect.getsource(parse_url)
        assert "parsed.params" in source
        assert "URI parameters" in source

    def test_normalized_url_has_no_params(self) -> None:
        """Test that normalized URLs don't include params field."""
        # Since params are rejected, this test verifies the normalization
        # would not include params if they somehow got through
        parsed = parse_url("scroll://example.com/page")
        assert ";" not in parsed.normalized


# =============================================================================
# Gap 3: Nested Lists Tests
# =============================================================================


class TestNestedLists:
    """Tests for Gap 3: Nested Lists."""

    def test_parse_nested_list_level_1(self) -> None:
        """Test parsing single asterisk list item (level 1)."""
        parser = ScrolltextParser()
        node = parser.parse_line("* Item")
        assert isinstance(node, ListItem)
        assert node.text == "Item"
        assert node.level == 1

    def test_parse_nested_list_level_2(self) -> None:
        """Test parsing double asterisk list item (level 2)."""
        parser = ScrolltextParser()
        node = parser.parse_line("** Nested item")
        assert isinstance(node, ListItem)
        assert node.text == "Nested item"
        assert node.level == 2

    def test_parse_nested_list_level_3(self) -> None:
        """Test parsing triple asterisk list item (level 3)."""
        parser = ScrolltextParser()
        node = parser.parse_line("*** Deep item")
        assert isinstance(node, ListItem)
        assert node.text == "Deep item"
        assert node.level == 3

    def test_parse_nested_list_level_4(self) -> None:
        """Test parsing quadruple asterisk list item (level 4)."""
        parser = ScrolltextParser()
        node = parser.parse_line("**** Deepest item")
        assert isinstance(node, ListItem)
        assert node.text == "Deepest item"
        assert node.level == 4

    def test_parse_nested_list_max_depth(self) -> None:
        """Test that 5+ asterisks are not parsed as list items."""
        parser = ScrolltextParser()
        # 5 asterisks should become a paragraph, not a list
        node = parser.parse_line("***** Too deep")
        assert isinstance(node, Paragraph)

    def test_nested_list_to_html(self) -> None:
        """Test HTML rendering of nested lists."""
        doc = parse_scrolltext("* Level 1\n** Level 2\n*** Level 3\n** Back to 2")
        html = doc.to_html()
        # Should have nested ul tags
        assert "<ul>" in html
        assert "</ul>" in html
        assert "<li>" in html

    def test_nested_list_to_gemtext(self) -> None:
        """Test Gemtext rendering of nested lists."""
        doc = parse_scrolltext("* Level 1\n** Level 2")
        gemtext = doc.to_gemtext()
        assert "* Level 1" in gemtext
        assert "** Level 2" in gemtext

    def test_nested_list_to_plain(self) -> None:
        """Test plain text rendering of nested lists."""
        doc = parse_scrolltext("* Level 1\n** Level 2")
        plain = doc.to_plain()
        assert "• Level 1" in plain
        assert "  • Level 2" in plain  # Indented


# =============================================================================
# Gap 4: Ordered Lists Tests
# =============================================================================


class TestOrderedLists:
    """Tests for Gap 4: Ordered Lists."""

    def test_parse_ordered_list_numeric(self) -> None:
        """Test parsing numeric ordered list item."""
        parser = ScrolltextParser()
        node = parser.parse_line("* 1. First item")
        assert isinstance(node, ListItem)
        assert node.ordered is True
        assert node.marker == "1"
        assert node.text == "First item"

    def test_parse_ordered_list_multi_digit(self) -> None:
        """Test parsing multi-digit ordered list item."""
        parser = ScrolltextParser()
        node = parser.parse_line("* 23. Twenty-third")
        assert isinstance(node, ListItem)
        assert node.ordered is True
        assert node.marker == "23"

    def test_parse_ordered_list_alpha_lower(self) -> None:
        """Test parsing lowercase alphabetic ordered list item."""
        parser = ScrolltextParser()
        node = parser.parse_line("* a. Alpha item")
        assert isinstance(node, ListItem)
        assert node.ordered is True
        assert node.marker == "a"
        assert node.text == "Alpha item"

    def test_parse_ordered_list_alpha_upper(self) -> None:
        """Test parsing uppercase alphabetic ordered list item."""
        parser = ScrolltextParser()
        node = parser.parse_line("* B. Beta item")
        assert isinstance(node, ListItem)
        assert node.ordered is True
        assert node.marker == "B"

    def test_parse_ordered_list_nested(self) -> None:
        """Test parsing nested ordered list."""
        parser = ScrolltextParser()
        node = parser.parse_line("** 1. Nested ordered")
        assert isinstance(node, ListItem)
        assert node.level == 2
        assert node.ordered is True
        assert node.marker == "1"

    def test_ordered_list_preserves_number(self) -> None:
        """Test that ordered list marker is preserved."""
        parser = ScrolltextParser()
        node = parser.parse_line("* 42. Answer")
        assert node.marker == "42"

    def test_ordered_list_to_html(self) -> None:
        """Test HTML rendering uses ol tag for ordered lists."""
        doc = parse_scrolltext("* 1. First\n* 2. Second")
        html = doc.to_html()
        assert "<ol>" in html
        assert "</ol>" in html

    def test_unordered_list_remains_unordered(self) -> None:
        """Test that items without markers stay unordered."""
        parser = ScrolltextParser()
        node = parser.parse_line("* Regular item")
        assert isinstance(node, ListItem)
        assert node.ordered is False
        assert node.marker == ""


# =============================================================================
# Gap 5: Inline Markup Tests
# =============================================================================


class TestInlineMarkup:
    """Tests for Gap 5: Inline Markup."""

    def test_inline_strong_markup(self) -> None:
        """Test parsing *strong* markup."""
        spans = parse_inline("Hello *world* today")
        assert len(spans) == 3
        assert spans[0].text == "Hello "
        assert spans[0].strong is False
        assert spans[1].text == "world"
        assert spans[1].strong is True
        assert spans[2].text == " today"
        assert spans[2].strong is False

    def test_inline_emphasis_markup(self) -> None:
        """Test parsing _emphasis_ markup."""
        spans = parse_inline("This is _important_ text")
        assert any(span.emphasis and span.text == "important" for span in spans)

    def test_inline_code_markup(self) -> None:
        """Test parsing `code` markup."""
        spans = parse_inline("Use the `print()` function")
        assert any(span.code and span.text == "print()" for span in spans)

    def test_inline_combined_markup(self) -> None:
        """Test parsing combined *_bold italic_* markup."""
        spans = parse_inline("*bold _both_ bold*")
        # Should have bold text, and "both" should be both bold and italic
        bold_spans = [s for s in spans if s.strong]
        assert len(bold_spans) > 0

    def test_inline_unclosed_toggle_closes_at_eol(self) -> None:
        """Test that unclosed toggles auto-close at end of line."""
        spans = parse_inline("Hello *unclosed")
        # Should have two spans: "Hello " and "unclosed"
        assert len(spans) == 2
        # The second span should have strong toggled
        assert spans[1].strong is True

    def test_inline_toggle_between_punctuation_ignored(self) -> None:
        """Test that toggle between punctuation/symbols is not a toggle."""
        # According to spec, (*) should not toggle strong
        spans = parse_inline("test(*)")
        # The * should not be interpreted as a toggle since it's between ( and )
        assert len(spans) == 1
        assert spans[0].text == "test(*)"

    def test_inline_toggle_needs_nonwhitespace_adjacent(self) -> None:
        """Test that toggle needs non-whitespace on at least one side."""
        # * hello * - spaces around asterisks mean not toggles
        spans = parse_inline("test * hello * end")
        assert len(spans) == 1
        assert "* hello *" in spans[0].text

    def test_inline_html_rendering(self) -> None:
        """Test inline markup renders properly in HTML."""
        doc = parse_scrolltext("Hello *world* and _emphasis_")
        html = doc.to_html()
        assert "<strong>world</strong>" in html
        assert "<em>emphasis</em>" in html

    def test_inline_in_list_items(self) -> None:
        """Test inline markup works in list items."""
        doc = parse_scrolltext("* Item with *bold* text")
        html = doc.to_html()
        assert "<strong>bold</strong>" in html
        assert "<li>" in html

    def test_inline_in_quotes(self) -> None:
        """Test inline markup works in quotes."""
        doc = parse_scrolltext("> Quote with _emphasis_")
        html = doc.to_html()
        assert "<em>emphasis</em>" in html
        assert "<blockquote>" in html


# =============================================================================
# Gap 6: Linetype Escaping Tests
# =============================================================================


class TestLinetypeEscaping:
    """Tests for Gap 6: Linetype Escaping."""

    def test_escaped_heading(self) -> None:
        """Test that \\# becomes a paragraph with # as text."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\# Not a heading")
        assert isinstance(node, Paragraph)
        assert node.text == "# Not a heading"

    def test_escaped_list(self) -> None:
        """Test that \\* becomes a paragraph with * as text."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\* Not a list item")
        assert isinstance(node, Paragraph)
        assert node.text == "* Not a list item"

    def test_escaped_nested_list(self) -> None:
        """Test that \\** becomes a paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\** Double asterisk")
        assert isinstance(node, Paragraph)
        assert node.text == "** Double asterisk"

    def test_escaped_link(self) -> None:
        """Test that \\=> becomes a paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\=> /not-a-link")
        assert isinstance(node, Paragraph)
        assert node.text == "=> /not-a-link"

    def test_escaped_input_link(self) -> None:
        """Test that \\=: becomes a paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\=: /not-an-input")
        assert isinstance(node, Paragraph)
        assert node.text == "=: /not-an-input"

    def test_escaped_quote(self) -> None:
        """Test that \\> becomes a paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\> Not a quote")
        assert isinstance(node, Paragraph)
        assert node.text == "> Not a quote"

    def test_escaped_code_block(self) -> None:
        """Test that \\``` becomes a paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\```")
        assert isinstance(node, Paragraph)
        assert node.text == "```"

    def test_escaped_thematic_break(self) -> None:
        """Test that \\--- becomes a paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\---")
        assert isinstance(node, Paragraph)
        assert node.text == "---"

    def test_unescaped_backslash_is_paragraph(self) -> None:
        """Test that backslash not followed by pattern stays as paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("\\hello world")
        assert isinstance(node, Paragraph)
        # Backslash should be preserved since it's not escaping a known pattern
        assert node.text == "\\hello world"


# =============================================================================
# Gap 7: Zero-Width Space Handling Tests
# =============================================================================


class TestZeroWidthSpace:
    """Tests for Gap 7: Zero-Width Space Handling."""

    def test_zero_width_space_is_whitespace_for_toggle(self) -> None:
        """Test that U+200B is treated as whitespace for toggle validation.

        The toggle rule is: must have non-whitespace on at least one side.
        So `test*\u200b` - the * has 't' before it (valid), so it toggles.
        But `\u200b*\u200b` - the * has whitespace on both sides, so no toggle.
        """
        # Zero-width space on both sides prevents toggle
        spans = parse_inline("\u200b*\u200b hello")
        # The * has zero-width space on both sides - should NOT toggle
        assert len(spans) == 1
        assert "*" in spans[0].text

    def test_zero_width_space_with_valid_adjacent(self) -> None:
        """Test zero-width space doesn't block toggle with valid adjacent char."""
        spans = parse_inline("test*\u200bhello")
        # The * has 't' before it (valid non-whitespace), so it DOES toggle
        assert len(spans) == 2
        assert spans[1].strong is True

    def test_zero_width_space_before_toggle(self) -> None:
        """Test zero-width space behavior with toggles."""
        spans = parse_inline("test\u200b*hello*")
        # The first * has zero-width space before it (whitespace) but 'h' after it
        # This should toggle because 'h' is valid non-whitespace
        assert any(span.strong for span in spans)


# =============================================================================
# Gap 8: ISO8601 Date Validation Tests
# =============================================================================


class TestISO8601DateValidation:
    """Tests for Gap 8: ISO8601 Date Validation."""

    def test_valid_iso8601_date(self) -> None:
        """Test that valid ISO8601 dates are accepted."""
        from amatl.protocol.response import validate_iso8601_date

        assert validate_iso8601_date("2024-01-15T12:00:00Z") is True
        assert validate_iso8601_date("2024-12-31T23:59:59Z") is True

    def test_valid_iso8601_date_with_milliseconds(self) -> None:
        """Test that ISO8601 dates with milliseconds are accepted."""
        from amatl.protocol.response import validate_iso8601_date

        assert validate_iso8601_date("2024-01-15T12:00:00.123Z") is True
        assert validate_iso8601_date("2024-01-15T12:00:00.999999Z") is True

    def test_iso8601_requires_z_suffix(self) -> None:
        """Test that dates without Z suffix are rejected."""
        from amatl.protocol.response import validate_iso8601_date

        assert validate_iso8601_date("2024-01-15T12:00:00") is False
        assert validate_iso8601_date("2024-01-15T12:00:00+00:00") is False

    def test_empty_date_is_valid(self) -> None:
        """Test that empty dates are allowed (optional metadata)."""
        from amatl.protocol.response import validate_iso8601_date

        assert validate_iso8601_date("") is True

    def test_invalid_date_format_rejected(self) -> None:
        """Test that invalid date formats are rejected."""
        from amatl.protocol.response import validate_iso8601_date

        assert validate_iso8601_date("2024-01-15") is False  # No time
        assert validate_iso8601_date("not a date") is False
        assert validate_iso8601_date("2024/01/15T12:00:00Z") is False

    def test_invalid_date_value_rejected(self) -> None:
        """Test that invalid date values are rejected."""
        from amatl.protocol.response import validate_iso8601_date

        assert validate_iso8601_date("2024-99-99T12:00:00Z") is False
        assert validate_iso8601_date("2024-13-01T12:00:00Z") is False

    def test_response_success_validates_publish_date(self) -> None:
        """Test that ScrollResponse.success validates publish_date."""
        with pytest.raises(ValueError, match="publish_date"):
            ScrollResponse.success(
                StatusCode.SUCCESS_DEFAULT,
                "text/plain",
                publish_date="2024-01-15",  # Invalid: no time/Z suffix
            )

    def test_response_success_validates_modification_date(self) -> None:
        """Test that ScrollResponse.success validates modification_date."""
        with pytest.raises(ValueError, match="modification_date"):
            ScrollResponse.success(
                StatusCode.SUCCESS_DEFAULT,
                "text/plain",
                modification_date="invalid",
            )

    def test_response_success_accepts_valid_dates(self) -> None:
        """Test that valid dates are accepted in ScrollResponse.success."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/plain",
            publish_date="2024-01-15T12:00:00Z",
            modification_date="2024-02-01T00:00:00Z",
        )
        assert resp.publish_date == "2024-01-15T12:00:00Z"
        assert resp.modification_date == "2024-02-01T00:00:00Z"

    def test_response_success_accepts_empty_dates(self) -> None:
        """Test that empty dates are accepted (optional metadata)."""
        resp = ScrollResponse.success(
            StatusCode.SUCCESS_DEFAULT,
            "text/plain",
        )
        assert resp.publish_date == ""
        assert resp.modification_date == ""
