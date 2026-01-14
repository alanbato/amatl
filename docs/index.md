# Amatl

**A modern Python implementation of the Scroll network protocol**

Amatl (pronounced "ah-MAH-tl", meaning "paper" in Nahuatl) provides a complete implementation of the Scroll protocol, featuring both async client and server with a focus on simplicity, security, and developer experience.

---

## Why Amatl?

<div class="grid cards" markdown>

-   :material-rocket-launch: **Simple API**

    ---

    Clean async/await interface for both client and server, designed for ease of use

-   :material-lock: **Security First**

    ---

    TOFU certificate validation, TLS by default, and auto-generated certificates for quick setup

-   :material-translate: **Language Negotiation**

    ---

    Built-in BCP47 language tag support for serving multilingual content

-   :material-file-document: **Scrolltext Parser**

    ---

    Full scrolltext markup parser with conversion to HTML, Gemtext, and plain text

</div>

---

## Quick Example

Get started in seconds with both client and server:

=== "Client"

    ```python
    import asyncio
    from amatl import ScrollClient

    async def main():
        async with ScrollClient(languages=["en-US", "en"]) as client:
            response = await client.get("scroll://example.net/")

            if response.is_success:
                print(response.body.decode())

    asyncio.run(main())
    ```

=== "Server"

    ```python
    import asyncio
    from pathlib import Path
    from amatl.server import ServerConfig, ScrollServer

    async def main():
        config = ServerConfig(
            hostname="localhost",
            port=5699,
            document_root=Path("./public"),
        )

        server = ScrollServer(config)
        await server.serve_forever()

    asyncio.run(main())
    ```

=== "CLI"

    ```bash
    # Start a server (auto-generates TLS certificate)
    amatl serve ./public

    # Fetch a resource
    amatl get scroll://example.net/

    # Manage trusted certificates
    amatl tofu list
    amatl tofu trust example.net
    ```

---

## Installation

!!! tip "Recommended: Install with uv"

    ```bash
    # As a standalone CLI tool
    uv tool install amatl

    # Or add to your project
    uv add amatl
    ```

!!! note "Alternative: Install with pip"

    ```bash
    pip install amatl
    ```

**Requirements:** Python 3.10 or higher

---

## Key Features

### Server Capabilities

- **Static File Serving** - Serve files from a directory with automatic MIME type detection
- **Language Negotiation** - Serve language-specific variants based on client preferences
- **UDC Content Categories** - Classify content using Universal Decimal Classification codes
- **TOML Configuration** - Flexible configuration with sensible defaults
- **Auto-Generated Certificates** - Start serving immediately without manual TLS setup

### Client Capabilities

- **TOFU Validation** - Trust-On-First-Use certificate verification
- **Async/Await API** - Modern Python async interface
- **Redirect Handling** - Automatic redirect following with loop detection
- **Metadata Requests** - Fetch resource abstracts without full content
- **CLI Interface** - Full-featured command-line client

### Content Processing

- **Scrolltext Parser** - Parse scrolltext markup to AST
- **Format Conversion** - Convert to HTML, Gemtext, or plain text
- **Link Relations** - Support for semantic link annotations
- **Inline Markup** - Bold, italic, and code formatting

---

## Documentation Sections

<div class="grid cards" markdown>

-   :material-rocket-launch: **[Getting Started](installation.md)**

    ---

    Installation, quick start guide, and your first Scroll server

    [:octicons-arrow-right-24: Get started](installation.md)

-   :material-book-open-variant: **[Tutorials](tutorials/index.md)**

    ---

    Step-by-step lessons for building Scroll servers and clients

    [:octicons-arrow-right-24: Learn by doing](tutorials/index.md)

-   :material-compass: **[How-To Guides](how-to/index.md)**

    ---

    Practical guides for common tasks and configuration

    [:octicons-arrow-right-24: Solve problems](how-to/index.md)

-   :material-file-document: **[Reference](reference/index.md)**

    ---

    Complete API reference, CLI commands, and configuration options

    [:octicons-arrow-right-24: Look up details](reference/index.md)

-   :material-lightbulb-on: **[Explanation](explanation/index.md)**

    ---

    Understanding the Scroll protocol, TOFU, and architecture

    [:octicons-arrow-right-24: Understand concepts](explanation/index.md)

</div>

---

## What is Scroll?

The Scroll protocol is a TLS-based protocol for serving lightweight hypertext documents. Key features include:

- **Language Negotiation** - Clients specify preferred languages via BCP47 tags
- **Metadata Requests** - Fetch document abstracts without downloading full content
- **UDC Categories** - Content classification using Universal Decimal Classification
- **Scrolltext Markup** - Simple markup format similar to Gemtext with extensions

Scroll sits between the simplicity of Gemini and the complexity of HTTP, adding features like language negotiation while maintaining a minimal footprint.

---

## Next Steps

Ready to get started? Here's what to do next:

1. **[Install Amatl](installation.md)** - Get up and running in minutes
2. **[Quick Start Guide](quickstart.md)** - Build your first Scroll server
3. **[Explore Tutorials](tutorials/index.md)** - Learn by building real projects
4. **[Read the Reference](reference/index.md)** - Look up CLI commands and configuration
