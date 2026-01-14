# Quick Start

Get up and running with Amatl in minutes. This guide covers the essentials for both serving and fetching Scroll content.

## Start a Server

The quickest way to serve content is with the CLI:

```bash
# Create a directory with some content
mkdir -p public
echo "# Welcome to My Scroll Server" > public/index.scroll

# Start serving (auto-generates TLS certificate)
amatl serve ./public
```

You'll see output like:

```
Generating self-signed certificate for localhost...
Certificate saved to /home/user/.amatl/certs/localhost.crt
Amatl Scroll Server
Document root: /path/to/public
Listening on: localhost:5699
TLS enabled: /home/user/.amatl/certs/localhost.crt
```

Your server is now running at `scroll://localhost:5699/`.

## Fetch Content

In another terminal, fetch content from your server:

```bash
# Basic request
amatl get scroll://localhost:5699/

# With verbose output to see headers
amatl get -v scroll://localhost:5699/
```

The first request will automatically trust the server's certificate (TOFU).

## Create Scrolltext Content

Scrolltext is a simple markup format. Create `public/about.scroll`:

```markdown
# About This Site

Welcome to my Scroll server! This is a simple example.

## Features

* Easy to set up
* Language negotiation
* Automatic TLS

=> / Back to home
=> scroll://example.net/ Visit another site
```

Fetch it:

```bash
amatl get scroll://localhost:5699/about.scroll
```

## Language Variants

Serve content in multiple languages by creating language-specific files:

```bash
# English version (default)
echo "# Welcome" > public/index.scroll

# French version
echo "# Bienvenue" > public/index.fr.scroll

# Spanish version
echo "# Bienvenido" > public/index.es.scroll
```

Request with language preferences:

```bash
# Request French, fall back to English
amatl get scroll://localhost:5699/ --languages fr,en

# Request Spanish
amatl get scroll://localhost:5699/ --languages es
```

## Using the Python API

### Client Example

```python
import asyncio
from amatl import ScrollClient

async def main():
    async with ScrollClient(languages=["en"]) as client:
        # Fetch a resource
        response = await client.get("scroll://localhost:5699/")

        if response.is_success:
            print(f"Status: {response.status}")
            print(f"Content-Type: {response.mime_type}")
            print(response.body.decode())
        else:
            print(f"Error: {response.status} - {response.meta}")

asyncio.run(main())
```

### Server Example

```python
import asyncio
from pathlib import Path
from amatl.server import ServerConfig, ScrollServer

async def main():
    config = ServerConfig(
        hostname="localhost",
        port=5699,
        document_root=Path("./public"),
        default_language="en",
    )

    # Certificate is auto-generated if not specified
    server = ScrollServer(config)

    print(f"Serving on scroll://{config.hostname}:{config.port}/")
    await server.serve_forever()

asyncio.run(main())
```

### Parse Scrolltext

```python
from amatl import parse_scrolltext

content = """
# My Document

This is a paragraph with *bold* and _italic_ text.

=> /link Click here
=> /search [Citation] A reference

```python
print("Hello!")
```
"""

doc = parse_scrolltext(content)

# Access document properties
print(f"Title: {doc.title}")
print(f"Links: {len(doc.links)}")

# Convert to other formats
html = doc.to_html()
gemtext = doc.to_gemtext()
plain = doc.to_plain()
```

## Manage Trusted Certificates

View and manage your TOFU certificate database:

```bash
# List all trusted hosts
amatl tofu list

# Trust a new host manually
amatl tofu trust example.net

# Revoke trust for a host
amatl tofu revoke example.net

# Export/import for backup
amatl tofu export trusted.toml
amatl tofu import trusted.toml
```

## Next Steps

Now that you have the basics:

- **[Tutorials](tutorials/index.md)** - In-depth guides for building servers and clients
- **[How-To Guides](how-to/index.md)** - Solve specific problems
- **[CLI Reference](reference/cli.md)** - Complete command documentation
- **[Configuration](reference/configuration.md)** - Server configuration options
