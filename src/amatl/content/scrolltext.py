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
    """List item with nesting and ordering support.

    Attributes:
        text: Item text content (without list marker prefix).
        level: Nesting level (1-4, corresponding to *, **, ***, ****).
        ordered: True if this is an ordered list item (has number/letter prefix).
        marker: The ordering marker for ordered lists ("1", "2", "a", "b", etc.).

    Examples:
        >>> item = ListItem(text="First item")
        >>> item.text
        'First item'
        >>> item.level
        1

        >>> item = ListItem(text="Nested", level=2, ordered=True, marker="a")
        >>> item.ordered
        True
    """

    text: str
    level: int = 1
    ordered: bool = False
    marker: str = ""


@dataclass
class ThematicBreak:
    """Thematic break (horizontal rule)."""

    pass


@dataclass
class TextSpan:
    """A span of text with optional inline formatting.

    Attributes:
        text: The text content.
        strong: Bold/strong formatting (*text*).
        emphasis: Italic/emphasis formatting (_text_).
        code: Inline code formatting (`text`).

    Examples:
        >>> span = TextSpan(text="hello", strong=True)
        >>> span.strong
        True
    """

    text: str
    strong: bool = False
    emphasis: bool = False
    code: bool = False


# Whitespace characters for inline markup purposes (including zero-width space)
_WHITESPACE_CHARS = frozenset(" \t\n\r\u200b")


def parse_inline(text: str) -> list[TextSpan]:
    """Parse inline markup (* _ `) within text.

    Toggle rules (per Scroll spec):
    - Each toggle (* _ `) must have non-whitespace on at least one side
    - That non-whitespace cannot be the toggle character itself
    - A toggle between two punctuation/symbol characters is not a toggle
    - Unclosed toggles auto-close at end of text
    - Zero-width space (U+200B) is treated as whitespace

    Args:
        text: Text with potential inline markup.

    Returns:
        List of TextSpan objects.

    Examples:
        >>> spans = parse_inline("Hello *world*")
        >>> len(spans)
        3
        >>> spans[1].strong
        True
        >>> spans[1].text
        'world'
    """
    import unicodedata

    if not text:
        return [TextSpan(text="")]

    def is_whitespace(char: str | None) -> bool:
        """Check if char is whitespace (including zero-width space)."""
        return char is None or char in _WHITESPACE_CHARS

    def is_valid_toggle(pos: int) -> bool:
        """Check if character at position is a valid toggle."""
        char = text[pos]
        prev_char = text[pos - 1] if pos > 0 else None
        next_char = text[pos + 1] if pos < len(text) - 1 else None

        # Must have non-whitespace on at least one side that isn't the toggle char
        prev_valid = (
            prev_char is not None and not is_whitespace(prev_char) and prev_char != char
        )
        next_valid = (
            next_char is not None and not is_whitespace(next_char) and next_char != char
        )

        if not (prev_valid or next_valid):
            return False

        # Check if between two punctuation/symbols - not a toggle
        if prev_char and next_char:
            prev_cat = unicodedata.category(prev_char)
            next_cat = unicodedata.category(next_char)
            # P = punctuation, S = symbol
            if prev_cat.startswith(("P", "S")) and next_cat.startswith(("P", "S")):
                return False

        return True

    spans: list[TextSpan] = []
    current_text = ""
    strong = False
    emphasis = False
    code = False

    toggles = {"*": "strong", "_": "emphasis", "`": "code"}

    i = 0
    while i < len(text):
        char = text[i]

        if char in toggles and is_valid_toggle(i):
            # Save current span if non-empty
            if current_text:
                spans.append(
                    TextSpan(
                        text=current_text, strong=strong, emphasis=emphasis, code=code
                    )
                )
                current_text = ""

            # Toggle the formatting
            if char == "*":
                strong = not strong
            elif char == "_":
                emphasis = not emphasis
            elif char == "`":
                code = not code
        else:
            current_text += char

        i += 1

    # Add final span (unclosed toggles auto-close)
    if current_text or strong or emphasis or code:
        spans.append(
            TextSpan(text=current_text, strong=strong, emphasis=emphasis, code=code)
        )

    return spans if spans else [TextSpan(text="")]


def _render_spans_html(spans: list[TextSpan]) -> str:
    """Render list of TextSpan to HTML.

    Args:
        spans: List of text spans with formatting.

    Returns:
        HTML string with proper tags.
    """
    import html as html_module

    result = []
    for span in spans:
        text = html_module.escape(span.text)

        if span.code:
            text = f"<code>{text}</code>"
        if span.emphasis:
            text = f"<em>{text}</em>"
        if span.strong:
            text = f"<strong>{text}</strong>"

        result.append(text)

    return "".join(result)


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
        # Stack of (level, is_ordered) for tracking nested lists
        list_stack: list[tuple[int, bool]] = []

        def close_lists_to_level(target_level: int) -> None:
            """Close nested lists down to target level."""
            while list_stack and list_stack[-1][0] >= target_level:
                _, was_ordered = list_stack.pop()
                tag = "ol" if was_ordered else "ul"
                lines.append(f"</{tag}>")

        def close_all_lists() -> None:
            """Close all open lists."""
            close_lists_to_level(0)

        for node in self.nodes:
            # Close lists if we're not in a list item
            if not isinstance(node, ListItem):
                close_all_lists()

            if isinstance(node, Heading):
                text = html_module.escape(node.text)
                lines.append(f"<h{node.level}>{text}</h{node.level}>")
            elif isinstance(node, Paragraph):
                # Parse inline markup for paragraphs
                spans = parse_inline(node.text)
                text = _render_spans_html(spans)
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
                # Parse inline markup for quotes
                spans = parse_inline(node.text)
                text = _render_spans_html(spans)
                lines.append(f"<blockquote><p>{text}</p></blockquote>")
            elif isinstance(node, ListItem):
                # Handle nested lists with proper opening/closing
                target_level = node.level

                # Close deeper nesting levels
                close_lists_to_level(target_level)

                # Open new list if needed (at this level or if empty stack)
                if not list_stack or list_stack[-1][0] < target_level:
                    tag = "ol" if node.ordered else "ul"
                    lines.append(f"<{tag}>")
                    list_stack.append((target_level, node.ordered))

                # Parse inline markup for list items
                spans = parse_inline(node.text)
                text = _render_spans_html(spans)
                lines.append(f"<li>{text}</li>")
            elif isinstance(node, ThematicBreak):
                lines.append("<hr>")

        # Close any remaining open lists
        close_all_lists()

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
                # Use asterisks to represent nesting level in Gemtext
                prefix = "*" * node.level
                lines.append(f"{prefix} {node.text}")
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
                # Indent nested items
                indent = "  " * (node.level - 1)
                lines.append(f"{indent}• {node.text}")
            elif isinstance(node, ThematicBreak):
                lines.append("---")

        return "\n".join(lines)


# Regex for parsing link lines
_LINK_RELATION_PATTERN = re.compile(r"\[([^\]]*)\]")

# Linetype escape sequences - backslash followed by these prefixes
# converts the line to a paragraph with the backslash removed
_ESCAPE_PATTERNS = (
    "\\*",
    "\\**",
    "\\***",
    "\\****",
    "\\#",
    "\\##",
    "\\###",
    "\\####",
    "\\#####",
    "\\>",
    "\\=>",
    "\\=:",
    "\\```",
    "\\---",
)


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
        # Handle linetype escaping - backslash at start escapes line prefixes
        # Must check this before code blocks since \``` should also escape
        if line.startswith("\\"):
            for pattern in _ESCAPE_PATTERNS:
                if line.startswith(pattern):
                    # Return as paragraph with backslash removed
                    return Paragraph(text=line[1:])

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

        # List item (1-4 asterisks followed by space)
        if line.startswith("*"):
            level = 0
            for char in line:
                if char == "*":
                    level += 1
                else:
                    break

            # Valid: 1-4 asterisks followed by space, or just asterisks alone
            if 1 <= level <= 4 and (len(line) == level or line[level] == " "):
                text = line[level:].strip() if len(line) > level else ""
                ordered, marker = self._detect_ordered_list(text)
                if ordered:
                    text = self._strip_ordered_prefix(text)
                return ListItem(text=text, level=level, ordered=ordered, marker=marker)

        # Thematic break
        if line.strip() == "---":
            return ThematicBreak()

        # Blank line - skip
        if not line.strip():
            return None

        # Paragraph (default)
        return Paragraph(text=line)

    def _detect_ordered_list(self, text: str) -> tuple[bool, str]:
        """Detect if list item text starts with an ordered list marker.

        Ordered list markers are:
        - Digits followed by a dot (e.g., "1.", "23.")
        - Single letter a-z or A-Z followed by a dot (e.g., "a.", "B.")

        Args:
            text: List item text to check.

        Returns:
            (is_ordered, marker) tuple where marker is the number/letter.

        Examples:
            >>> parser = ScrolltextParser()
            >>> parser._detect_ordered_list("1. Item")
            (True, '1')
            >>> parser._detect_ordered_list("a. Item")
            (True, 'a')
            >>> parser._detect_ordered_list("Item")
            (False, '')
        """
        if not text:
            return False, ""

        # Check for digit(s) followed by dot
        i = 0
        while i < len(text) and text[i].isdigit():
            i += 1

        if i > 0 and i < len(text) and text[i] == ".":
            return True, text[:i]

        # Check for single letter a-z or A-Z followed by dot
        if len(text) >= 2 and text[0].isalpha() and text[1] == ".":
            return True, text[0]

        return False, ""

    def _strip_ordered_prefix(self, text: str) -> str:
        """Remove ordered list prefix (e.g., '1. ' or 'a. ') from text.

        Args:
            text: Text with ordered list prefix.

        Returns:
            Text with prefix stripped.

        Examples:
            >>> parser = ScrolltextParser()
            >>> parser._strip_ordered_prefix("1. Item")
            'Item'
            >>> parser._strip_ordered_prefix("a. Item")
            'Item'
        """
        dot_pos = text.find(".")
        if dot_pos != -1 and dot_pos + 1 < len(text):
            return text[dot_pos + 1 :].lstrip()
        return text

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
