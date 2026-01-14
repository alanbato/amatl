# Amatl

A modern Python implementation of the [Scroll protocol](https://scroll.wiki) for serving lightweight, multilingual hypertext documents.

## Features

- **Async Client & Server** - Built on asyncio for high performance
- **Language Negotiation** - Serve content in multiple languages with BCP47 tags
- **TOFU Security** - Trust-On-First-Use certificate verification
- **Auto TLS** - Self-signed certificates generated automatically
- **Scrolltext Parser** - Convert to HTML, Gemtext, or plain text

## Installation

```bash
uv add amatl    # or: pip install amatl
```

Requires Python 3.10+.

## Quick Start

```bash
# Serve files (TLS auto-generated)
amatl serve ./public

# Fetch a resource
amatl get scroll://example.net/

# With language preference
amatl get scroll://example.net/ --languages fr,en
```

## Library Usage

```python
import asyncio
from amatl import ScrollClient

async def main():
    async with ScrollClient(languages=["en"]) as client:
        response = await client.get("scroll://example.net/")
        if response.is_success:
            print(response.body.decode())

asyncio.run(main())
```

## Documentation

Full documentation is available at [amatl.readthedocs.io](https://amatl.readthedocs.io):

- [Installation Guide](https://amatl.readthedocs.io/installation/)
- [Quick Start](https://amatl.readthedocs.io/quickstart/)
- [Tutorials](https://amatl.readthedocs.io/tutorials/)
- [CLI Reference](https://amatl.readthedocs.io/reference/cli/)
- [API Reference](https://amatl.readthedocs.io/reference/api/)

## License

MIT
