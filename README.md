# Amatl

A Python implementation of the [Scroll network protocol](https://scroll.wiki), providing both a client and server with a command-line interface.

Scroll is a TLS-based protocol similar to Gemini, designed for serving lightweight hypertext documents with built-in language negotiation and content categorization.

## Features

- **Async client** with TOFU (Trust-On-First-Use) certificate verification
- **Static file server** with language negotiation and auto-generated TLS certificates
- **Scrolltext parser** with conversion to HTML, Gemtext, and plain text
- **CLI tools** for fetching resources, running servers, and managing trusted certificates

## Installation

Requires Python 3.10+.

```bash
# Using uv (recommended)
uv add amatl

# Using pip
pip install amatl
```

## Quick Start

### Fetching a Resource

```bash
# Basic request
amatl get scroll://example.net/

# With language preferences
amatl get scroll://example.net/article.scroll --languages fr,en

# Show response headers
amatl get -v scroll://example.net/
```

### Running a Server

```bash
# Serve files from a directory (auto-generates TLS certificate)
amatl serve ./public

# Specify host and port
amatl serve ./public --host example.com --port 5700

# Use existing certificate
amatl serve ./public --cert cert.pem --key key.pem
```

## CLI Reference

### `amatl get <url>`

Fetch a resource from a Scroll server.

| Option | Description |
|--------|-------------|
| `-l, --languages` | Comma-separated BCP47 language tags (default: `en`) |
| `-r, --max-redirects` | Maximum redirects to follow (default: 5) |
| `--no-redirects` | Do not follow redirects |
| `-t, --timeout` | Request timeout in seconds (default: 30) |
| `-v, --verbose` | Show response headers |
| `--no-trust` | Disable auto-trust of new certificates |

### `amatl meta <url>`

Fetch resource metadata/abstract without the full content.

```bash
amatl meta scroll://example.net/article.scroll
```

### `amatl serve [directory]`

Start a Scroll server.

| Option | Description |
|--------|-------------|
| `-c, --config` | Path to TOML configuration file |
| `-h, --host` | Hostname to bind to (default: localhost) |
| `-p, --port` | Port to listen on (default: 5699) |
| `--cert` | Path to TLS certificate |
| `--key` | Path to TLS private key |
| `--language` | Default language for content negotiation |

If no certificate is provided, a self-signed certificate is automatically generated and stored in `~/.amatl/certs/`.

### `amatl parse <file>`

Parse a scrolltext file and convert to another format.

```bash
# Convert to HTML
amatl parse document.scroll --format html

# Convert to Gemtext
amatl parse document.scroll --format gemtext -o output.gmi

# Convert to plain text
amatl parse document.scroll --format plain

# Read from stdin
echo "# Hello" | amatl parse - --format html
```

### `amatl validate <file>`

Validate a scrolltext file for syntax errors.

```bash
amatl validate document.scroll

# Show document structure
amatl validate document.scroll --verbose
```

### `amatl tofu`

Manage the TOFU certificate database.

```bash
# List trusted hosts
amatl tofu list

# Trust a new host
amatl tofu trust example.net

# Revoke trust
amatl tofu revoke example.net

# Export/import database
amatl tofu export trusted.toml
amatl tofu import trusted.toml
```

## Library Usage

### Client

```python
import asyncio
from amatl import ScrollClient

async def main():
    async with ScrollClient(languages=["en-US", "en"]) as client:
        # Fetch a resource
        response = await client.get("scroll://example.net/")

        if response.is_success:
            print(response.body.decode())

        # Fetch metadata only
        meta = await client.get_metadata("scroll://example.net/article.scroll")
        print(f"Author: {meta.author}")

asyncio.run(main())
```

### Server

```python
import asyncio
from pathlib import Path
from amatl.server import ServerConfig, ScrollServer

async def main():
    config = ServerConfig(
        hostname="localhost",
        port=5699,
        cert_path=Path("cert.pem"),
        key_path=Path("key.pem"),
        document_root=Path("./public"),
        default_language="en",
    )

    server = ScrollServer(config)
    await server.serve_forever()

asyncio.run(main())
```

### Scrolltext Parser

```python
from amatl import parse_scrolltext

doc = parse_scrolltext("""
# Welcome

This is a paragraph with *bold* and _italic_ text.

=> /about About this site
=> /contact Contact us

```python
print("Hello, Scroll!")
```
""")

# Access document properties
print(doc.title)  # "Welcome"
print(doc.links)  # List of Link nodes

# Convert to other formats
html = doc.to_html()
gemtext = doc.to_gemtext()
plain = doc.to_plain()
```

## Scrolltext Format

Scrolltext is a line-based markup format similar to Gemtext:

```
# Heading 1
## Heading 2 (up to 5 levels)

Regular paragraph text with *bold*, _italic_, and `code`.

=> /link Link text
=> /link [Citation] Link with relation
=: /search Search input link

> Blockquote

* Unordered list item
** Nested item
* 1. Ordered list item
* a. Lettered list item

---

```python
# Code block with language tag
print("Hello")
```
```

### Link Relations

Links can include semantic relations in brackets:

- `[Citation]` - Reference to a source
- `[Cross-reference]` - Related content
- `[Alternate]` - Alternative version
- `[+]` / `[-]` - Positive/negative sentiment
- `[Custom text]` - Custom relation type

## Server Configuration

Create a `server.toml` file:

```toml
[server]
hostname = "example.com"
port = 5699
cert_path = "/etc/ssl/cert.pem"
key_path = "/etc/ssl/key.pem"
timeout = 30.0

[content]
document_root = "/var/www/scroll"
default_language = "en"

# UDC category mappings (0-9)
[categories]
"/science/**" = 5
"/literature/**" = 8
"/history/**" = 9
```

Then run:

```bash
amatl serve --config server.toml
```

## Language Negotiation

The server supports language variants of files. For a request to `/article.scroll` with language preferences `fr,en`:

1. First looks for `/article.fr.scroll`
2. Falls back to `/article.en.scroll`
3. Falls back to `/article.scroll`

## Certificate Management

Amatl uses TOFU (Trust-On-First-Use) for certificate verification:

- First connection to a host automatically trusts its certificate
- Subsequent connections verify the certificate matches
- Certificate changes trigger a warning (potential MITM attack)
- Use `amatl tofu trust <host>` to manually update trusted certificates

The TOFU database is stored at `~/.amatl/tofu.db`.

## License

MIT
