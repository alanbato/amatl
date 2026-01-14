# Working with Scrolltext

In this tutorial, you'll learn how to parse, manipulate, and convert scrolltext documents using Amatl's content processing API.

## What You'll Learn

- Parse scrolltext into an AST
- Work with different node types
- Handle link relations
- Convert to HTML, Gemtext, and plain text
- Process inline markup

## Step 1: Parse a Document

Start by parsing a simple scrolltext document.

Create `parse_example.py`:

```python
"""Basic scrolltext parsing."""

from amatl import parse_scrolltext

content = """
# Welcome to Scrolltext

This is a paragraph with some text.

## Section One

* First item
* Second item
** Nested item

=> /link A simple link
=> /reference [Citation] A citation link

> This is a blockquote

```python
print("Hello, Scroll!")
```

---

The end.
"""

# Parse the document
doc = parse_scrolltext(content)

# Access document properties
print(f"Title: {doc.title}")
print(f"Total nodes: {len(doc.nodes)}")
print(f"Headings: {len(doc.headings)}")
print(f"Links: {len(doc.links)}")
```

Run it:

```bash
uv run python parse_example.py
```

## Step 2: Work with Node Types

Scrolltext documents are composed of different node types. Let's explore them.

Create `node_types.py`:

```python
"""Explore scrolltext node types."""

from amatl import parse_scrolltext
from amatl.content import (
    Heading,
    Paragraph,
    Link,
    CodeBlock,
    Quote,
    ListItem,
    ThematicBreak,
)

content = """
# Main Title

A paragraph of text.

## Subsection

* List item one
* 1. Ordered item
** Nested item

=> /page A link
=: /search Search input

> A quote

```python
code = "example"
```

---
"""

doc = parse_scrolltext(content)

# Iterate through all nodes
for node in doc.nodes:
    if isinstance(node, Heading):
        print(f"Heading (H{node.level}): {node.text}")

    elif isinstance(node, Paragraph):
        print(f"Paragraph: {node.text[:50]}...")

    elif isinstance(node, Link):
        link_type = "Input" if node.is_input else "Link"
        print(f"{link_type}: {node.url} -> {node.text or '(no text)'}")

    elif isinstance(node, CodeBlock):
        tag = node.tag or "plain"
        print(f"Code ({tag}): {len(node.content)} chars")

    elif isinstance(node, Quote):
        print(f"Quote: {node.text}")

    elif isinstance(node, ListItem):
        ordered = "ordered" if node.ordered else "unordered"
        print(f"List (L{node.level}, {ordered}): {node.text}")

    elif isinstance(node, ThematicBreak):
        print("--- (thematic break)")
```

## Step 3: Link Relations

Scrolltext supports semantic link relations. Let's work with them.

Create `link_relations.py`:

```python
"""Work with link relations."""

from amatl import parse_scrolltext
from amatl.content import LinkRelationType, LinkSentiment

content = """
# References

Here are some links with relations:

=> /source [Citation] The original source
=> /related [Cross-reference] Related article
=> /alternate [Alternate] Alternative version
=> /good [+] Positive recommendation
=> /bad [-] Negative review
=> /custom [My Custom Type] Custom relation
=> /plain Plain link without relation
"""

doc = parse_scrolltext(content)

for link in doc.links:
    print(f"\nURL: {link.url}")
    print(f"Text: {link.text}")

    if link.relation:
        rel = link.relation
        print(f"Relation Type: {rel.relation_type.name}")
        print(f"Sentiment: {rel.sentiment.name}")

        if rel.relation_type == LinkRelationType.CUSTOM:
            print(f"Custom Text: {rel.custom_text}")
    else:
        print("Relation: None")
```

## Step 4: Format Conversion

Convert scrolltext to different output formats.

Create `convert_formats.py`:

```python
"""Convert scrolltext to different formats."""

from amatl import parse_scrolltext

content = """
# My Document

This is a paragraph with *bold* and _italic_ text.

## Code Example

```python
def hello():
    print("Hello!")
```

## Links

=> /about About
=> /contact [Citation] Contact page

* First item
* Second item

> A thoughtful quote

---

The end.
"""

doc = parse_scrolltext(content)

# Convert to HTML
print("=== HTML ===")
print(doc.to_html())
print()

# Convert to Gemtext
print("=== GEMTEXT ===")
print(doc.to_gemtext())
print()

# Convert to plain text
print("=== PLAIN TEXT ===")
print(doc.to_plain())
```

## Step 5: Process Inline Markup

Scrolltext supports inline formatting. Let's explore how it's parsed.

Create `inline_markup.py`:

```python
"""Work with inline markup."""

from amatl.content.scrolltext import parse_inline, TextSpan

# Parse inline markup
texts = [
    "Plain text without markup",
    "Text with *bold* words",
    "Text with _italic_ words",
    "Text with `code` spans",
    "*Bold* and _italic_ and `code`",
    "Nested *bold _and italic_* text",
    "Unclosed *bold text",
]

for text in texts:
    print(f"\nInput: {text!r}")
    spans = parse_inline(text)

    for span in spans:
        flags = []
        if span.strong:
            flags.append("bold")
        if span.emphasis:
            flags.append("italic")
        if span.code:
            flags.append("code")

        flag_str = f" [{', '.join(flags)}]" if flags else ""
        print(f"  {span.text!r}{flag_str}")
```

## Step 6: Build a Document Programmatically

You can also build scrolltext documents in code.

Create `build_document.py`:

```python
"""Build a scrolltext document programmatically."""

from amatl.content import (
    ScrolltextDocument,
    Heading,
    Paragraph,
    Link,
    ListItem,
    CodeBlock,
    Quote,
    ThematicBreak,
    LinkRelation,
    LinkRelationType,
    LinkSentiment,
)

# Build nodes
nodes = [
    Heading(level=1, text="Generated Document"),
    Paragraph(text="This document was built programmatically."),
    Heading(level=2, text="Features"),
    ListItem(text="Dynamic content generation", level=1),
    ListItem(text="Type-safe node construction", level=1),
    ListItem(text="Full format support", level=1),
    Heading(level=2, text="Links"),
    Link(
        url="/api",
        text="API Documentation",
        relation=LinkRelation(
            relation_type=LinkRelationType.CROSS_REFERENCE,
            sentiment=LinkSentiment.POSITIVE,
        ),
    ),
    Link(url="/source", text="Source Code"),
    ThematicBreak(),
    Quote(text="Building documents in code is powerful."),
    Heading(level=2, text="Example Code"),
    CodeBlock(
        content='doc = ScrolltextDocument(nodes)\nprint(doc.to_html())',
        tag="python",
    ),
]

# Create document
doc = ScrolltextDocument(nodes=nodes)

# Output in different formats
print("=== Title ===")
print(doc.title)
print()

print("=== As Gemtext ===")
print(doc.to_gemtext())
```

## Step 7: Extract Information

Use the AST to extract specific information from documents.

Create `extract_info.py`:

```python
"""Extract information from scrolltext documents."""

from amatl import parse_scrolltext
from amatl.content import Link, Heading, CodeBlock

content = """
# Tutorial: Getting Started

Welcome to the tutorial.

## Prerequisites

You need Python 3.10+.

=> https://python.org Download Python
=> /install Installation guide

## Step 1: Install

```bash
pip install amatl
```

## Step 2: Create Server

```python
from amatl.server import ScrollServer
server = ScrollServer(config)
```

=> /next [Cross-reference] Next tutorial

## Conclusion

You're ready to go!

=> / Home
=> /tutorials All tutorials
"""

doc = parse_scrolltext(content)


def extract_outline(doc) -> list[str]:
    """Extract document outline from headings."""
    outline = []
    for node in doc.nodes:
        if isinstance(node, Heading):
            indent = "  " * (node.level - 1)
            outline.append(f"{indent}{node.text}")
    return outline


def extract_external_links(doc) -> list[tuple[str, str]]:
    """Extract external links (http/https)."""
    links = []
    for node in doc.nodes:
        if isinstance(node, Link):
            if node.url.startswith(("http://", "https://")):
                links.append((node.url, node.text or node.url))
    return links


def extract_code_blocks(doc) -> dict[str, list[str]]:
    """Group code blocks by language."""
    blocks: dict[str, list[str]] = {}
    for node in doc.nodes:
        if isinstance(node, CodeBlock):
            lang = node.tag or "plain"
            if lang not in blocks:
                blocks[lang] = []
            blocks[lang].append(node.content)
    return blocks


# Use the extractors
print("=== Document Outline ===")
for line in extract_outline(doc):
    print(line)

print("\n=== External Links ===")
for url, text in extract_external_links(doc):
    print(f"  {text}: {url}")

print("\n=== Code Blocks by Language ===")
for lang, codes in extract_code_blocks(doc).items():
    print(f"  {lang}: {len(codes)} block(s)")
    for code in codes:
        print(f"    {code[:40]}...")
```

## What You've Learned

In this tutorial, you:

- [x] Parsed scrolltext into an AST
- [x] Worked with different node types
- [x] Handled link relations and sentiments
- [x] Converted between formats (HTML, Gemtext, plain)
- [x] Processed inline markup
- [x] Built documents programmatically
- [x] Extracted structured information

## Next Steps

- **[Scrolltext Reference](../reference/scrolltext.md)** - Complete format specification
- **[Protocol API](../reference/api/protocol.md)** - Low-level protocol details
- **[Content Categories](../how-to/content-categories.md)** - UDC classification
