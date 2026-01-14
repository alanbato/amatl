# Your First Scroll Server

In this tutorial, you'll build a complete Scroll server that serves static files with language negotiation. By the end, you'll have a working server that can serve multilingual content.

## What You'll Build

A Scroll server that:

- Serves static scrolltext files
- Supports multiple languages
- Uses auto-generated TLS certificates
- Can be configured via TOML

## Step 1: Project Setup

Create a new directory for your project:

```bash
mkdir my-scroll-site
cd my-scroll-site
```

Initialize with uv and add amatl:

```bash
uv init
uv add amatl
```

Create the content directory:

```bash
mkdir -p content
```

## Step 2: Create Your First Page

Create `content/index.scroll`:

```markdown
# Welcome to My Scroll Site

This is a simple Scroll server built with Amatl.

## What is Scroll?

Scroll is a lightweight protocol for serving hypertext documents with built-in language negotiation.

=> /about About this site
=> /contact Contact me
```

Create `content/about.scroll`:

```markdown
# About

This site demonstrates the Scroll protocol using Amatl.

## Features

* Simple markup format
* Language negotiation
* TLS security

=> / Back to home
```

## Step 3: Start the Server

The quickest way to serve your content:

```bash
amatl serve ./content
```

Your server is now running! Open another terminal and test it:

```bash
amatl get scroll://localhost:5699/
amatl get scroll://localhost:5699/about.scroll
```

## Step 4: Add Language Variants

One of Scroll's key features is language negotiation. Let's add French and Spanish versions.

Create `content/index.fr.scroll`:

```markdown
# Bienvenue sur Mon Site Scroll

Ceci est un serveur Scroll simple construit avec Amatl.

## Qu'est-ce que Scroll?

Scroll est un protocole léger pour servir des documents hypertexte avec négociation de langue intégrée.

=> /about À propos de ce site
=> /contact Me contacter
```

Create `content/index.es.scroll`:

```markdown
# Bienvenido a Mi Sitio Scroll

Este es un servidor Scroll simple construido con Amatl.

## ¿Qué es Scroll?

Scroll es un protocolo ligero para servir documentos de hipertexto con negociación de idioma incorporada.

=> /about Acerca de este sitio
=> /contact Contáctame
```

Now test language negotiation:

```bash
# Request French
amatl get scroll://localhost:5699/ --languages fr

# Request Spanish
amatl get scroll://localhost:5699/ --languages es

# Request German (falls back to default)
amatl get scroll://localhost:5699/ --languages de
```

## Step 5: Create a Configuration File

For more control, create a TOML configuration file.

Create `server.toml`:

```toml
[server]
hostname = "localhost"
port = 5699
timeout = 30.0

[content]
document_root = "./content"
default_language = "en"
```

Run with the config file:

```bash
amatl serve --config server.toml
```

## Step 6: Programmatic Server

For more flexibility, create a Python script that runs the server.

Create `server.py`:

```python
"""My Scroll Server."""

import asyncio
from pathlib import Path

from amatl.server import ScrollServer, ServerConfig


async def main():
    # Configure the server
    config = ServerConfig(
        hostname="localhost",
        port=5699,
        document_root=Path("./content"),
        default_language="en",
    )

    # Create and start the server
    server = ScrollServer(config)

    print(f"Starting Scroll server...")
    print(f"Document root: {config.document_root}")
    print(f"Listening on: scroll://{config.hostname}:{config.port}/")

    try:
        await server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")


if __name__ == "__main__":
    asyncio.run(main())
```

Run it:

```bash
uv run python server.py
```

## Step 7: Add More Content

Let's add a page with code examples and links.

Create `content/examples.scroll`:

```markdown
# Code Examples

Here are some code examples for using Amatl.

## Python Client

```python
from amatl import ScrollClient

async with ScrollClient() as client:
    response = await client.get("scroll://example.net/")
    print(response.body.decode())
```

## Links

=> https://github.com/alanbato/amatl [Citation] Amatl on GitHub
=> / Back to home
```

## What You've Learned

In this tutorial, you:

- [x] Set up a Scroll server project
- [x] Created scrolltext content files
- [x] Added language variants for multilingual support
- [x] Used TOML configuration
- [x] Created a programmatic server script

## Next Steps

- **[Building a Client](building-a-client.md)** - Create a client application
- **[Working with Scrolltext](working-with-scrolltext.md)** - Parse and convert content
- **[Configure Server](../how-to/configure-server.md)** - Advanced configuration options
