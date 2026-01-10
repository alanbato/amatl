"""Scrolltext markup parser for Scroll protocol.

Scrolltext line types:
  # Heading 1
  ## Heading 2 (up to 5 levels)
  => URL Link text
  => URL [Citation] Link text with relation
  =: URL Input link text
  ``` Code block
  > Quote
  * List item
  ---

Link relations:
  => URL [Citation] Text - citation link
  => URL [+] Positive sentiment
  => URL [-Cross-reference] Negative cross-reference
  => URL [Alternate] Custom relation type
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class LinkRelationType(Enum):
    """Standard link relation types."""

    CITATION = "Citation"
    CROSS_REFERENCE = "Cross-reference"
    ALTERNATE = "Alternate"
    CUSTOM = "Custom"


class LinkSentiment(Enum):
    """Link relation sentiment."""

    POSITIVE = "+"
    NEGATIVE = "-"
    NEUTRAL = ""


@dataclass
class LinkRelation:
    """Represents a link relation from brackets.

    Attributes:
        relation_type: The type of relation (Citation, Cross-reference, etc.).
        sentiment: Positive (+), negative (-), or neutral.
        custom_text: Custom relation text if type is CUSTOM.

    Examples:
        >>> rel = LinkRelation.parse("Citation")
        >>> rel.relation_type
        <LinkRelationType.CITATION: 'Citation'>

        >>> rel = LinkRelation.parse("+")
        >>> rel.sentiment
        <LinkSentiment.POSITIVE: '+'>
    """

    relation_type: LinkRelationType
    sentiment: LinkSentiment
    custom_text: str = ""

    @classmethod
    def parse(cls, bracket_content: str) -> LinkRelation | None:
        """Parse link relation from bracket content.

        Args:
            bracket_content: Content inside brackets
                            (e.g., "Citation", "+", "-Cross-reference").

        Returns:
            LinkRelation or None if empty/invalid.

        Examples:
            >>> rel = LinkRelation.parse("Citation")
            >>> rel.relation_type
            <LinkRelationType.CITATION: 'Citation'>

            >>> rel = LinkRelation.parse("+")
            >>> rel.sentiment
            <LinkSentiment.POSITIVE: '+'>

            >>> rel = LinkRelation.parse("-Cross-reference")
            >>> rel.sentiment
            <LinkSentiment.NEGATIVE: '-'>
            >>> rel.relation_type
            <LinkRelationType.CROSS_REFERENCE: 'Cross-reference'>
        """
        if not bracket_content:
            return None

        content = bracket_content.strip()
        if not content:
            return None

        # Check for sentiment prefix
        sentiment = LinkSentiment.NEUTRAL
        if content.startswith("+"):
            sentiment = LinkSentiment.POSITIVE
            content = content[1:]
        elif content.startswith("-"):
            sentiment = LinkSentiment.NEGATIVE
            content = content[1:]

        # If only sentiment marker, no type
        if not content:
            return cls(
                relation_type=LinkRelationType.CUSTOM,
                sentiment=sentiment,
                custom_text="",
            )

        # Check for standard relation types
        content_lower = content.lower()
        if content_lower == "citation":
            return cls(relation_type=LinkRelationType.CITATION, sentiment=sentiment)
        elif content_lower == "cross-reference":
            return cls(
                relation_type=LinkRelationType.CROSS_REFERENCE, sentiment=sentiment
            )
        elif content_lower == "alternate":
            return cls(relation_type=LinkRelationType.ALTERNATE, sentiment=sentiment)
        else:
            return cls(
                relation_type=LinkRelationType.CUSTOM,
                sentiment=sentiment,
                custom_text=content,
            )

    def __str__(self) -> str:
        """Return bracket representation."""
        prefix = self.sentiment.value
        if self.relation_type == LinkRelationType.CUSTOM:
            return f"[{prefix}{self.custom_text}]"
        return f"[{prefix}{self.relation_type.value}]"


class ScrolltextNode(Protocol):
    """Protocol for scrolltext AST nodes."""

    pass


@dataclass
class Heading:
    """Heading line.

    Attributes:
        level: Heading level (1-5).
        text: Heading text content.

    Examples:
        >>> heading = Heading(level=1, text="Welcome")
        >>> heading.level
        1
    """

    level: int
    text: str


@dataclass
class Paragraph:
    """Paragraph (text line).

    Attributes:
        text: Paragraph text content (without inline markup parsing).

    Examples:
        >>> para = Paragraph(text="Hello world")
        >>> para.text
        'Hello world'
    """

    text: str


@dataclass
class Link:
    """Link line.

    Attributes:
        url: Link target URL.
        text: Link text (optional).
        relation: Link relation (optional).
        is_input: True for input links (=:), False for regular (=>).

    Examples:
        >>> link = Link(url="/page", text="Click here")
        >>> link.url
        '/page'
    """

    url: str
    text: str = ""
    relation: LinkRelation | None = None
    is_input: bool = False


@dataclass
class CodeBlock:
    """Code block.

    Attributes:
        content: Code content (multiple lines joined by newlines).
        tag: Format identifier (optional, e.g., "python", "json").

    Examples:
        >>> block = CodeBlock(content="print('hello')", tag="python")
        >>> block.tag
        'python'
    """

    content: str
    tag: str = ""


@dataclass
class Quote:
    """Quote line.

    Attributes:
        text: Quote text content.

    Examples:
        >>> quote = Quote(text="To be or not to be")
        >>> quote.text
        'To be or not to be'
    """

    text: str


@dataclass
class ListItem:
    """List item.

    Attributes:
        text: Item text content.

    Examples:
        >>> item = ListItem(text="First item")
        >>> item.text
        'First item'
    """

    text: str


@dataclass
class ThematicBreak:
    """Thematic break (horizontal rule)."""

    pass


@dataclass
class ScrolltextDocument:
    """Parsed scrolltext document.

    Attributes:
        nodes: List of AST nodes.

    Examples:
        >>> doc = ScrolltextParser().parse_document("# Title\\n\\nHello")
        >>> doc.title
        'Title'
    """

    nodes: list[ScrolltextNode]

    @property
    def title(self) -> str | None:
        """Get document title from first H1.

        Returns:
            Title text or None if no H1.

        Examples:
            >>> doc = ScrolltextParser().parse_document("# My Title\\n\\nContent")
            >>> doc.title
            'My Title'
        """
        for node in self.nodes:
            if isinstance(node, Heading) and node.level == 1:
                return node.text
        return None

    @property
    def links(self) -> list[Link]:
        """Get all links in the document.

        Returns:
            List of Link nodes.
        """
        return [node for node in self.nodes if isinstance(node, Link)]

    @property
    def headings(self) -> list[Heading]:
        """Get all headings in the document.

        Returns:
            List of Heading nodes.
        """
        return [node for node in self.nodes if isinstance(node, Heading)]

    def to_html(self) -> str:
        """Convert scrolltext document to HTML.

        Returns:
            HTML string with semantic markup.

        Examples:
            >>> doc = parse_scrolltext("# Title\\n\\nParagraph text")
            >>> html = doc.to_html()
            >>> "<h1>Title</h1>" in html
            True
        """
        import html as html_module

        lines: list[str] = []
        in_list = False

        for node in self.nodes:
            # Close list if we're not in a list item
            if in_list and not isinstance(node, ListItem):
                lines.append("</ul>")
                in_list = False

            if isinstance(node, Heading):
                text = html_module.escape(node.text)
                lines.append(f"<h{node.level}>{text}</h{node.level}>")
            elif isinstance(node, Paragraph):
                text = html_module.escape(node.text)
                lines.append(f"<p>{text}</p>")
            elif isinstance(node, Link):
                url = html_module.escape(node.url)
                text = html_module.escape(node.text or node.url)
                if node.is_input:
                    lines.append(
                        f'<form action="{url}"><input type="text">'
                        f'<button type="submit">{text}</button></form>'
                    )
                else:
                    lines.append(f'<p><a href="{url}">{text}</a></p>')
            elif isinstance(node, CodeBlock):
                content = html_module.escape(node.content)
                if node.tag:
                    tag = html_module.escape(node.tag)
                    lines.append(
                        f'<pre><code class="language-{tag}">{content}</code></pre>'
                    )
                else:
                    lines.append(f"<pre><code>{content}</code></pre>")
            elif isinstance(node, Quote):
                text = html_module.escape(node.text)
                lines.append(f"<blockquote><p>{text}</p></blockquote>")
            elif isinstance(node, ListItem):
                if not in_list:
                    lines.append("<ul>")
                    in_list = True
                text = html_module.escape(node.text)
                lines.append(f"<li>{text}</li>")
            elif isinstance(node, ThematicBreak):
                lines.append("<hr>")

        # Close any open list
        if in_list:
            lines.append("</ul>")

        return "\n".join(lines)

    def to_gemtext(self) -> str:
        """Convert scrolltext document to Gemtext (Gemini markup).

        Note: Some scrolltext features (link relations, input links) are
        converted to their closest Gemtext equivalent.

        Returns:
            Gemtext string compatible with Gemini protocol.

        Examples:
            >>> doc = parse_scrolltext("# Title\\n\\n=> /link Click here")
            >>> gemtext = doc.to_gemtext()
            >>> "# Title" in gemtext
            True
        """
        lines: list[str] = []

        for node in self.nodes:
            if isinstance(node, Heading):
                prefix = "#" * min(node.level, 3)  # Gemtext only has 3 levels
                lines.append(f"{prefix} {node.text}")
            elif isinstance(node, Paragraph):
                lines.append(node.text)
            elif isinstance(node, Link):
                # Gemtext uses => for all links
                text = f" {node.text}" if node.text else ""
                lines.append(f"=> {node.url}{text}")
            elif isinstance(node, CodeBlock):
                tag = node.tag if node.tag else ""
                lines.append(f"```{tag}")
                lines.append(node.content)
                lines.append("```")
            elif isinstance(node, Quote):
                lines.append(f"> {node.text}")
            elif isinstance(node, ListItem):
                lines.append(f"* {node.text}")
            elif isinstance(node, ThematicBreak):
                # Gemtext doesn't have thematic breaks, use empty line
                lines.append("")

        return "\n".join(lines)

    def to_plain(self) -> str:
        """Convert scrolltext document to plain text.

        Strips all markup and formatting, leaving only text content.
        Useful for search indexing or text-to-speech.

        Returns:
            Plain text with no formatting.

        Examples:
            >>> doc = parse_scrolltext("# Title\\n\\n=> /link Click here")
            >>> plain = doc.to_plain()
            >>> "Title" in plain
            True
            >>> "=>" in plain
            False
        """
        lines: list[str] = []

        for node in self.nodes:
            if isinstance(node, Heading):
                lines.append(node.text)
                lines.append("")  # Blank line after headings
            elif isinstance(node, Paragraph):
                lines.append(node.text)
            elif isinstance(node, Link):
                if node.text:
                    lines.append(f"{node.text} ({node.url})")
                else:
                    lines.append(node.url)
            elif isinstance(node, CodeBlock):
                lines.append(node.content)
            elif isinstance(node, Quote):
                lines.append(f'"{node.text}"')
            elif isinstance(node, ListItem):
                lines.append(f"• {node.text}")
            elif isinstance(node, ThematicBreak):
                lines.append("---")

        return "\n".join(lines)


# Regex for parsing link lines
_LINK_RELATION_PATTERN = re.compile(r"\[([^\]]*)\]")


class ScrolltextParser:
    """Line-by-line scrolltext parser.

    This parser handles the line-level structure of scrolltext documents.
    Inline markup (bold, italic, code) is not parsed in Phase 1.

    Examples:
        >>> parser = ScrolltextParser()
        >>> doc = parser.parse_document("# Hello\\n\\nWorld\\n=> /link")
        >>> len(doc.nodes)
        3
        >>> doc.title
        'Hello'
    """

    def __init__(self) -> None:
        """Initialize parser state."""
        self.in_code_block: bool = False
        self.code_block_lines: list[str] = []
        self.code_block_tag: str = ""

    def reset(self) -> None:
        """Reset parser state for a new document."""
        self.in_code_block = False
        self.code_block_lines = []
        self.code_block_tag = ""

    def parse_line(self, line: str) -> ScrolltextNode | None:
        """Parse a single line.

        Args:
            line: Line to parse.

        Returns:
            ScrolltextNode or None if line is part of code block or blank.

        Examples:
            >>> parser = ScrolltextParser()
            >>> node = parser.parse_line("# Title")
            >>> isinstance(node, Heading)
            True
            >>> node.level
            1
        """
        # Handle code blocks
        if line.startswith("```"):
            if self.in_code_block:
                # End code block
                content = "\n".join(self.code_block_lines)
                tag = self.code_block_tag
                self.code_block_lines = []
                self.code_block_tag = ""
                self.in_code_block = False
                return CodeBlock(content=content, tag=tag)
            else:
                # Start code block
                self.in_code_block = True
                self.code_block_tag = line[3:].strip()
                return None

        if self.in_code_block:
            self.code_block_lines.append(line)
            return None

        # Headings (1-5 levels)
        if line.startswith("#"):
            level = 0
            for char in line:
                if char == "#":
                    level += 1
                else:
                    break

            if 1 <= level <= 5 and (len(line) == level or line[level] == " "):
                text = line[level:].strip()
                return Heading(level=level, text=text)

        # Links
        if line.startswith("=>"):
            return self._parse_link(line[2:].strip(), is_input=False)
        if line.startswith("=:"):
            return self._parse_link(line[2:].strip(), is_input=True)

        # Quote
        if line.startswith(">"):
            return Quote(text=line[1:].strip())

        # List item
        if line.startswith("* ") or line == "*":
            return ListItem(text=line[1:].strip() if len(line) > 1 else "")

        # Thematic break
        if line.strip() == "---":
            return ThematicBreak()

        # Blank line - skip
        if not line.strip():
            return None

        # Paragraph (default)
        return Paragraph(text=line)

    def _parse_link(self, content: str, is_input: bool) -> Link:
        """Parse link line content.

        Extracts URL, optional relation in brackets, and text.

        Args:
            content: Link line content after => or =:
            is_input: True if this is an input link (=:)

        Returns:
            Link node.
        """
        if not content:
            return Link(url="", text="", is_input=is_input)

        # Look for relation in brackets
        relation = None
        relation_match = _LINK_RELATION_PATTERN.search(content)
        if relation_match:
            relation_text = relation_match.group(1)
            relation = LinkRelation.parse(relation_text)
            # Remove relation from content
            start = relation_match.start()
            end = relation_match.end()
            content = content[:start] + content[end:]
            content = " ".join(content.split())  # Normalize whitespace

        # Split into URL and text
        parts = content.split(None, 1)
        url = parts[0] if parts else ""
        text = parts[1].strip() if len(parts) > 1 else ""

        return Link(url=url, text=text, relation=relation, is_input=is_input)

    def parse_document(self, text: str) -> ScrolltextDocument:
        """Parse complete scrolltext document.

        Args:
            text: Full document text.

        Returns:
            Parsed ScrolltextDocument.

        Examples:
            >>> parser = ScrolltextParser()
            >>> doc = parser.parse_document("# Hello\\n\\n=> /link Click here")
            >>> len(doc.nodes)
            2
            >>> doc.title
            'Hello'
        """
        self.reset()
        nodes: list[ScrolltextNode] = []

        for line in text.split("\n"):
            node = self.parse_line(line)
            if node is not None:
                nodes.append(node)

        # Handle unclosed code block
        if self.in_code_block:
            content = "\n".join(self.code_block_lines)
            nodes.append(CodeBlock(content=content, tag=self.code_block_tag))
            self.in_code_block = False
            self.code_block_lines = []

        return ScrolltextDocument(nodes=nodes)


def parse_scrolltext(text: str) -> ScrolltextDocument:
    """Convenience function to parse scrolltext.

    Args:
        text: Scrolltext content.

    Returns:
        Parsed ScrolltextDocument.

    Examples:
        >>> doc = parse_scrolltext("# Title\\n\\nParagraph text")
        >>> doc.title
        'Title'
    """
    return ScrolltextParser().parse_document(text)
