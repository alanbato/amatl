# Scroll Protocol

This article explains the Scroll protocol, its design philosophy, and how it compares to related protocols.

## What is Scroll?

Scroll is a lightweight, TLS-based protocol for serving hypertext documents. It sits between the simplicity of Gemini and the complexity of HTTP, adding features like language negotiation while maintaining a minimal footprint.

## Design Goals

### Simplicity

Scroll uses a request-response model with minimal complexity:

- Single-line requests
- Two-digit status codes
- No cookies or sessions
- No complex headers

### Security

TLS is mandatory, not optional:

- All connections must use TLS
- TOFU (Trust-On-First-Use) for certificate verification
- Client certificates for authentication (optional)

### Internationalization

Built-in language support:

- Clients specify language preferences
- Servers negotiate content based on preferences
- BCP47 language tags (e.g., `en-US`, `fr-CA`)

### Content Classification

UDC-based categorization:

- Success status codes indicate content category
- 10 categories based on Universal Decimal Classification
- Enables content filtering and discovery

## Protocol Overview

### Request Format

```
<url> [languages]\r\n
```

- URL: `scroll://hostname[:port]/path`
- Languages: Optional comma-separated BCP47 tags
- Maximum 1024 bytes

**Examples:**

```
scroll://example.net/\r\n
scroll://example.net/article.scroll en-US,fr\r\n
```

### Metadata Requests

Prefix URL with `+` to request metadata only:

```
+scroll://example.net/article.scroll en\r\n
```

Returns document abstract without full content.

### Response Format

```
<status> <meta>\r\n
[headers]\r\n
\r\n
[body]
```

**Success response (2x):**

```
20 text/scroll;Author Name;2024-01-15\r\n
\r\n
# Document Title
...
```

**Error response (5x):**

```
51 Resource not found\r\n
```

## Status Codes

### Design Philosophy

Two-digit codes in ranges:

| Range | Meaning |
|-------|---------|
| 10-19 | Input required |
| 20-29 | Success (with category) |
| 30-39 | Redirect |
| 40-49 | Temporary failure |
| 50-59 | Permanent failure |
| 60-69 | Client certificate |

### UDC Categories

Success codes (2x) encode content classification:

| Code | UDC Class | Topics |
|------|-----------|--------|
| 20 | 0 | Generalities, computer science |
| 21 | 1 | Philosophy, psychology |
| 22 | 2 | Religion, theology |
| 23 | 3 | Social sciences |
| 25 | 5 | Natural sciences, math |
| 26 | 6 | Technology, medicine |
| 27 | 7 | Arts, recreation |
| 28 | 8 | Literature, linguistics |
| 29 | 9 | History, geography |

## Comparison with Related Protocols

### vs Gemini

| Feature | Scroll | Gemini |
|---------|--------|--------|
| TLS Required | Yes | Yes |
| Language Negotiation | Yes | No |
| Content Categories | Yes | No |
| Metadata Requests | Yes | No |
| Status Code Range | 10-69 | 10-69 |
| Input Links | Yes | Yes |
| Markup Format | Scrolltext | Gemtext |

Scroll extends Gemini's model with internationalization and content classification.

### vs HTTP

| Feature | Scroll | HTTP |
|---------|--------|------|
| Complexity | Low | High |
| TLS Required | Yes | No |
| Cookies | No | Yes |
| Headers | Minimal | Extensive |
| Methods | GET only | Many |
| Content Negotiation | Language only | Full |

Scroll is deliberately simpler, sacrificing flexibility for simplicity.

### vs Gopher

| Feature | Scroll | Gopher |
|---------|--------|--------|
| Encryption | TLS | None |
| Hyperlinks | Yes | Limited |
| Content Types | Yes | Item types |
| Text Format | Scrolltext | Plain |

Scroll is a modern, secure alternative to Gopher.

## Scrolltext Markup

Scroll uses scrolltext, an extension of Gemtext:

### Line Types

```
# Heading (up to 5 levels)
Paragraph text
=> /link Link with optional text
=: /input Input link
> Quote
* List item (nestable)
```code block```
---
```

### Extensions over Gemtext

- **5 heading levels** (vs 3 in Gemtext)
- **Nested lists** (up to 4 levels)
- **Ordered lists** (numbered or lettered)
- **Link relations** (`[Citation]`, `[+]`, etc.)
- **Input links** (`=:` for user input)
- **Inline formatting** (`*bold*`, `_italic_`, `` `code` ``)

## Language Negotiation

### Client Preferences

Clients send preferred languages in order:

```
scroll://example.net/ fr-CA,fr,en
```

Meaning: French Canadian preferred, then French, then English.

### Server Resolution

Server looks for file variants:

1. `document.fr-CA.scroll`
2. `document.fr.scroll`
3. `document.en.scroll`
4. `document.scroll` (fallback)

### BCP47 Tags

Language tags follow BCP47 standard:

- `en` - English
- `en-US` - English (United States)
- `zh-Hans` - Chinese (Simplified)
- `sr-Latn` - Serbian (Latin script)

## Why Scroll?

### When to Use Scroll

- **Multilingual content** - Built-in language negotiation
- **Simple publishing** - Minimal server requirements
- **Privacy-focused** - No cookies, no tracking
- **Lightweight clients** - Easy to implement
- **Content discovery** - UDC categorization

### When Not to Use Scroll

- **Complex web apps** - Use HTTP
- **Real-time data** - Use WebSockets
- **Large file transfers** - Use HTTP with range requests
- **Existing infrastructure** - Leverage what you have

## Further Reading

- [Architecture](architecture.md) - How Amatl implements Scroll
- [Security Model](security-model.md) - TOFU and TLS details
- [Scrolltext Reference](../reference/scrolltext.md) - Full format specification
