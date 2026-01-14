# Scrolltext Format

Complete reference for the scrolltext markup format.

## Overview

Scrolltext is a line-based markup format similar to Gemtext, with extensions for:

- Link relations and sentiments
- Input links
- Nested lists with ordering
- Inline formatting (bold, italic, code)

## Line Types

### Headings

```
# Heading 1
## Heading 2
### Heading 3
#### Heading 4
##### Heading 5
```

- Up to 5 heading levels
- Must have space after `#` characters
- Used for document structure

### Paragraphs

Any line that doesn't match another type is a paragraph:

```
This is a paragraph of text.

This is another paragraph.
```

Blank lines separate paragraphs.

### Links

Standard links:

```
=> /path Link text
=> https://example.com External link
=> scroll://example.net/ Scroll link
```

Links with relations:

```
=> /source [Citation] Source document
=> /related [Cross-reference] Related article
=> /alt [Alternate] Alternative version
```

Links with sentiment:

```
=> /good [+] Positive recommendation
=> /bad [-] Negative review
=> /neutral [+Citation] Positive citation
```

### Input Links

Input links prompt for user input:

```
=: /search Search the site
=: /login?user= Enter username
```

### Code Blocks

Fenced code blocks with optional language tag:

````
```python
def hello():
    print("Hello!")
```

```
Plain code block
```
````

### Quotes

```
> This is a quote.
> Another quoted line.
```

### List Items

Unordered lists:

```
* First item
* Second item
** Nested item
*** Deeply nested
**** Maximum nesting (4 levels)
```

Ordered lists (prefix with number or letter):

```
* 1. First ordered item
* 2. Second ordered item
* a. Lettered item
* b. Another lettered item
```

### Thematic Break

```
---
```

Creates a horizontal rule / section break.

## Inline Formatting

Within paragraphs, quotes, and list items:

| Syntax | Result |
|--------|--------|
| `*bold*` | **bold** |
| `_italic_` | *italic* |
| `` `code` `` | `code` |

### Toggle Rules

- Toggle character must have non-whitespace on at least one side
- That non-whitespace cannot be the toggle character itself
- Toggle between two punctuation characters is not a toggle
- Unclosed toggles auto-close at end of text

**Valid:**
```
*bold* text
text *bold*
*bold*text*
```

**Not toggles:**
```
* asterisk at start (list item)
a * b (spaces on both sides)
(*) between punctuation
```

## Link Relations

### Standard Types

| Relation | Description |
|----------|-------------|
| `[Citation]` | Reference to a source |
| `[Cross-reference]` | Related content |
| `[Alternate]` | Alternative version |

### Sentiments

| Prefix | Meaning |
|--------|---------|
| `[+]` | Positive sentiment |
| `[-]` | Negative sentiment |
| (none) | Neutral |

### Combined

```
=> /link [+Citation] Positive citation
=> /link [-Cross-reference] Negative cross-reference
```

### Custom Relations

Any text in brackets becomes a custom relation:

```
=> /link [My Custom Type] Custom relation
```

## Escaping

Escape line-type prefixes with backslash:

```
\# Not a heading
\* Not a list item
\=> Not a link
\> Not a quote
\``` Not a code block
\--- Not a thematic break
```

The backslash is removed and the line becomes a paragraph.

## Document Structure

A typical scrolltext document:

```
# Document Title

Introduction paragraph with *bold* and _italic_ text.

## Section One

Content for section one.

* List item
* Another item
** Nested item

=> /link [Citation] A reference

## Section Two

> A blockquote

```python
# Code example
print("Hello")
```

---

## Conclusion

Final thoughts.

=> / Back to home
=> /contact Contact
```

## Python API

### Parsing

```python
from amatl import parse_scrolltext

doc = parse_scrolltext(content)

# Access properties
doc.title       # First H1 text
doc.nodes       # List of all nodes
doc.links       # List of Link nodes
doc.headings    # List of Heading nodes
```

### Node Types

```python
from amatl.content import (
    Heading,      # level: int, text: str
    Paragraph,    # text: str
    Link,         # url: str, text: str, relation: LinkRelation, is_input: bool
    CodeBlock,    # content: str, tag: str
    Quote,        # text: str
    ListItem,     # text: str, level: int, ordered: bool, marker: str
    ThematicBreak,
)
```

### Link Relations

```python
from amatl.content import (
    LinkRelation,
    LinkRelationType,
    LinkSentiment,
)

# Parse relation from bracket content
rel = LinkRelation.parse("+Citation")
rel.relation_type  # LinkRelationType.CITATION
rel.sentiment      # LinkSentiment.POSITIVE
```

### Format Conversion

```python
doc = parse_scrolltext(content)

html = doc.to_html()      # HTML output
gemtext = doc.to_gemtext()  # Gemtext output
plain = doc.to_plain()    # Plain text output
```

## MIME Type

The MIME type for scrolltext is:

```
text/scroll
```

## File Extension

Scrolltext files use the `.scroll` extension:

```
document.scroll
index.scroll
readme.scroll
```

## Comparison with Gemtext

| Feature | Scrolltext | Gemtext |
|---------|------------|---------|
| Heading levels | 5 | 3 |
| Link relations | Yes | No |
| Input links | Yes (`=:`) | No |
| Nested lists | Yes (4 levels) | No |
| Ordered lists | Yes | No |
| Inline formatting | Yes | No |
| Code block tags | Yes | Yes |
| Thematic breaks | Yes | No |

Scrolltext is a superset of Gemtext with additional features.
