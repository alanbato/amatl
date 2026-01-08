"""Tests for scrolltext parser."""


from amatl.content.scrolltext import (
    CodeBlock,
    Heading,
    Link,
    LinkRelation,
    LinkRelationType,
    LinkSentiment,
    ListItem,
    Paragraph,
    Quote,
    ScrolltextParser,
    ThematicBreak,
    parse_scrolltext,
)


class TestLinkRelation:
    """Tests for LinkRelation parsing."""

    def test_parse_citation(self) -> None:
        """Test parsing Citation relation."""
        rel = LinkRelation.parse("Citation")
        assert rel is not None
        assert rel.relation_type == LinkRelationType.CITATION
        assert rel.sentiment == LinkSentiment.NEUTRAL

    def test_parse_cross_reference(self) -> None:
        """Test parsing Cross-reference relation."""
        rel = LinkRelation.parse("Cross-reference")
        assert rel is not None
        assert rel.relation_type == LinkRelationType.CROSS_REFERENCE

    def test_parse_alternate(self) -> None:
        """Test parsing Alternate relation."""
        rel = LinkRelation.parse("Alternate")
        assert rel is not None
        assert rel.relation_type == LinkRelationType.ALTERNATE

    def test_parse_positive_sentiment(self) -> None:
        """Test parsing + sentiment marker."""
        rel = LinkRelation.parse("+")
        assert rel is not None
        assert rel.sentiment == LinkSentiment.POSITIVE
        assert rel.relation_type == LinkRelationType.CUSTOM

    def test_parse_negative_sentiment(self) -> None:
        """Test parsing - sentiment marker."""
        rel = LinkRelation.parse("-")
        assert rel is not None
        assert rel.sentiment == LinkSentiment.NEGATIVE

    def test_parse_positive_citation(self) -> None:
        """Test parsing +Citation combination."""
        rel = LinkRelation.parse("+Citation")
        assert rel is not None
        assert rel.sentiment == LinkSentiment.POSITIVE
        assert rel.relation_type == LinkRelationType.CITATION

    def test_parse_negative_cross_reference(self) -> None:
        """Test parsing -Cross-reference combination."""
        rel = LinkRelation.parse("-Cross-reference")
        assert rel is not None
        assert rel.sentiment == LinkSentiment.NEGATIVE
        assert rel.relation_type == LinkRelationType.CROSS_REFERENCE

    def test_parse_custom_relation(self) -> None:
        """Test parsing custom relation text."""
        rel = LinkRelation.parse("MyCustomType")
        assert rel is not None
        assert rel.relation_type == LinkRelationType.CUSTOM
        assert rel.custom_text == "MyCustomType"

    def test_parse_empty_returns_none(self) -> None:
        """Test parsing empty string returns None."""
        assert LinkRelation.parse("") is None
        assert LinkRelation.parse("   ") is None

    def test_case_insensitive(self) -> None:
        """Test that relation type parsing is case-insensitive."""
        rel = LinkRelation.parse("citation")
        assert rel is not None
        assert rel.relation_type == LinkRelationType.CITATION

    def test_str_representation(self) -> None:
        """Test string representation of link relation."""
        rel = LinkRelation.parse("+Citation")
        assert str(rel) == "[+Citation]"


class TestScrolltextParserHeadings:
    """Tests for heading parsing."""

    def test_h1(self) -> None:
        """Test parsing level 1 heading."""
        parser = ScrolltextParser()
        node = parser.parse_line("# Title")
        assert isinstance(node, Heading)
        assert node.level == 1
        assert node.text == "Title"

    def test_h2(self) -> None:
        """Test parsing level 2 heading."""
        parser = ScrolltextParser()
        node = parser.parse_line("## Section")
        assert isinstance(node, Heading)
        assert node.level == 2
        assert node.text == "Section"

    def test_h5(self) -> None:
        """Test parsing level 5 heading."""
        parser = ScrolltextParser()
        node = parser.parse_line("##### Deep")
        assert isinstance(node, Heading)
        assert node.level == 5

    def test_heading_with_extra_space(self) -> None:
        """Test heading with multiple spaces after #."""
        parser = ScrolltextParser()
        node = parser.parse_line("#  Title with space")
        assert isinstance(node, Heading)
        assert node.text == "Title with space"

    def test_not_heading_without_space(self) -> None:
        """Test that #text without space is a paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("#hashtag")
        assert isinstance(node, Paragraph)


class TestScrolltextParserLinks:
    """Tests for link parsing."""

    def test_simple_link(self) -> None:
        """Test parsing simple link."""
        parser = ScrolltextParser()
        node = parser.parse_line("=> /page Click here")
        assert isinstance(node, Link)
        assert node.url == "/page"
        assert node.text == "Click here"
        assert node.is_input is False

    def test_link_without_text(self) -> None:
        """Test parsing link without display text."""
        parser = ScrolltextParser()
        node = parser.parse_line("=> /page")
        assert isinstance(node, Link)
        assert node.url == "/page"
        assert node.text == ""

    def test_input_link(self) -> None:
        """Test parsing input link (=:)."""
        parser = ScrolltextParser()
        node = parser.parse_line("=: /search Search")
        assert isinstance(node, Link)
        assert node.is_input is True

    def test_link_with_relation(self) -> None:
        """Test parsing link with relation in brackets."""
        parser = ScrolltextParser()
        node = parser.parse_line("=> /source [Citation] Source material")
        assert isinstance(node, Link)
        assert node.relation is not None
        assert node.relation.relation_type == LinkRelationType.CITATION
        assert node.text == "Source material"

    def test_link_with_positive_sentiment(self) -> None:
        """Test parsing link with + sentiment."""
        parser = ScrolltextParser()
        node = parser.parse_line("=> /good [+] Recommended")
        assert isinstance(node, Link)
        assert node.relation is not None
        assert node.relation.sentiment == LinkSentiment.POSITIVE

    def test_link_with_negative_cross_reference(self) -> None:
        """Test parsing link with negative cross-reference."""
        parser = ScrolltextParser()
        node = parser.parse_line("=> /bad [-Cross-reference] Contradicts")
        assert isinstance(node, Link)
        assert node.relation is not None
        assert node.relation.sentiment == LinkSentiment.NEGATIVE
        assert node.relation.relation_type == LinkRelationType.CROSS_REFERENCE


class TestScrolltextParserCodeBlocks:
    """Tests for code block parsing."""

    def test_simple_code_block(self) -> None:
        """Test parsing simple code block."""
        parser = ScrolltextParser()
        doc = parser.parse_document("```\ncode here\n```")
        assert len(doc.nodes) == 1
        assert isinstance(doc.nodes[0], CodeBlock)
        assert doc.nodes[0].content == "code here"

    def test_code_block_with_tag(self) -> None:
        """Test parsing code block with language tag."""
        parser = ScrolltextParser()
        doc = parser.parse_document("```python\nprint('hello')\n```")
        assert isinstance(doc.nodes[0], CodeBlock)
        assert doc.nodes[0].tag == "python"
        assert doc.nodes[0].content == "print('hello')"

    def test_multiline_code_block(self) -> None:
        """Test parsing multi-line code block."""
        parser = ScrolltextParser()
        doc = parser.parse_document("```\nline 1\nline 2\nline 3\n```")
        assert isinstance(doc.nodes[0], CodeBlock)
        assert doc.nodes[0].content == "line 1\nline 2\nline 3"

    def test_unclosed_code_block(self) -> None:
        """Test that unclosed code block is still captured."""
        parser = ScrolltextParser()
        doc = parser.parse_document("```\ncode without close")
        assert len(doc.nodes) == 1
        assert isinstance(doc.nodes[0], CodeBlock)


class TestScrolltextParserQuotes:
    """Tests for quote parsing."""

    def test_simple_quote(self) -> None:
        """Test parsing simple quote."""
        parser = ScrolltextParser()
        node = parser.parse_line("> To be or not to be")
        assert isinstance(node, Quote)
        assert node.text == "To be or not to be"

    def test_empty_quote(self) -> None:
        """Test parsing empty quote line."""
        parser = ScrolltextParser()
        node = parser.parse_line(">")
        assert isinstance(node, Quote)
        assert node.text == ""


class TestScrolltextParserLists:
    """Tests for list item parsing."""

    def test_list_item(self) -> None:
        """Test parsing list item."""
        parser = ScrolltextParser()
        node = parser.parse_line("* First item")
        assert isinstance(node, ListItem)
        assert node.text == "First item"

    def test_empty_list_item(self) -> None:
        """Test parsing list item with no text."""
        parser = ScrolltextParser()
        node = parser.parse_line("*")
        assert isinstance(node, ListItem)
        assert node.text == ""


class TestScrolltextParserThematicBreak:
    """Tests for thematic break parsing."""

    def test_thematic_break(self) -> None:
        """Test parsing thematic break."""
        parser = ScrolltextParser()
        node = parser.parse_line("---")
        assert isinstance(node, ThematicBreak)

    def test_thematic_break_with_whitespace(self) -> None:
        """Test parsing thematic break with surrounding whitespace."""
        parser = ScrolltextParser()
        node = parser.parse_line("  ---  ")
        assert isinstance(node, ThematicBreak)


class TestScrolltextParserParagraphs:
    """Tests for paragraph parsing."""

    def test_paragraph(self) -> None:
        """Test parsing regular text as paragraph."""
        parser = ScrolltextParser()
        node = parser.parse_line("This is a paragraph.")
        assert isinstance(node, Paragraph)
        assert node.text == "This is a paragraph."

    def test_blank_line_returns_none(self) -> None:
        """Test that blank lines return None."""
        parser = ScrolltextParser()
        assert parser.parse_line("") is None
        assert parser.parse_line("   ") is None


class TestScrolltextDocument:
    """Tests for ScrolltextDocument."""

    def test_title_property(self) -> None:
        """Test title extraction from first H1."""
        doc = parse_scrolltext("# My Title\n\nContent here")
        assert doc.title == "My Title"

    def test_title_not_first_line(self) -> None:
        """Test title from H1 that's not first line."""
        doc = parse_scrolltext("Some intro\n\n# Actual Title")
        assert doc.title == "Actual Title"

    def test_no_title(self) -> None:
        """Test document without H1."""
        doc = parse_scrolltext("## Not a title\n\nJust content")
        assert doc.title is None

    def test_links_property(self) -> None:
        """Test links extraction."""
        doc = parse_scrolltext("# Title\n=> /link1 First\n=> /link2 Second")
        links = doc.links
        assert len(links) == 2
        assert links[0].url == "/link1"
        assert links[1].url == "/link2"

    def test_headings_property(self) -> None:
        """Test headings extraction."""
        doc = parse_scrolltext("# Title\n## Section\n### Subsection")
        headings = doc.headings
        assert len(headings) == 3
        assert headings[0].level == 1
        assert headings[1].level == 2


class TestScrolltextParser:
    """Tests for ScrolltextParser class."""

    def test_parser_reset(self) -> None:
        """Test that parser resets between documents."""
        parser = ScrolltextParser()
        doc1 = parser.parse_document("```\ncode\n```")
        doc2 = parser.parse_document("# Title")
        assert isinstance(doc1.nodes[0], CodeBlock)
        assert isinstance(doc2.nodes[0], Heading)

    def test_full_document(self) -> None:
        """Test parsing complete document with multiple elements."""
        content = """# Welcome

This is a paragraph.

=> /page [Citation] A link

> A famous quote

* Item one
* Item two

---

```python
print("hello")
```
"""
        doc = parse_scrolltext(content)
        assert doc.title == "Welcome"
        assert len(doc.links) == 1
        assert len([n for n in doc.nodes if isinstance(n, Quote)]) == 1
        assert len([n for n in doc.nodes if isinstance(n, ListItem)]) == 2
        assert len([n for n in doc.nodes if isinstance(n, ThematicBreak)]) == 1
        assert len([n for n in doc.nodes if isinstance(n, CodeBlock)]) == 1


class TestParseScrolltextFunction:
    """Tests for convenience parse_scrolltext function."""

    def test_convenience_function(self) -> None:
        """Test that parse_scrolltext works correctly."""
        doc = parse_scrolltext("# Hello\n\nWorld")
        assert doc.title == "Hello"
        assert len(doc.nodes) == 2
