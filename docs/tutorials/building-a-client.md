# Building a Client

In this tutorial, you'll build a Scroll client application that fetches content, handles certificates, and processes responses. You'll learn how to use the async API effectively.

## What You'll Build

A client application that:

- Fetches resources from Scroll servers
- Handles TOFU certificate verification
- Processes different response types
- Follows redirects
- Handles errors gracefully

## Step 1: Basic Client

Start with a simple script that fetches a single resource.

Create `client.py`:

```python
"""Basic Scroll client example."""

import asyncio

from amatl import ScrollClient


async def main():
    # Create a client with language preferences
    async with ScrollClient(languages=["en-US", "en"]) as client:
        # Fetch a resource
        url = "scroll://localhost:5699/"
        print(f"Fetching {url}...")

        response = await client.get(url)

        # Check if successful
        if response.is_success:
            print(f"Status: {response.status}")
            print(f"Content-Type: {response.mime_type}")
            print()
            print(response.body.decode())
        else:
            print(f"Error: {response.status} - {response.meta}")


if __name__ == "__main__":
    asyncio.run(main())
```

Run it:

```bash
uv run python client.py
```

## Step 2: Handle Different Response Types

Scroll servers return different status codes. Let's handle them properly.

Update `client.py`:

```python
"""Scroll client with response handling."""

import asyncio

from amatl import ScrollClient, StatusCode, is_success, is_redirect, is_error


async def fetch_resource(client: ScrollClient, url: str) -> None:
    """Fetch a resource and handle the response appropriately."""
    print(f"Fetching {url}...")

    response = await client.get(url)
    status = response.status

    # Success responses (2x)
    if is_success(status):
        print(f"Success: {status}")

        if response.mime_type:
            print(f"Content-Type: {response.mime_type}")
        if response.author:
            print(f"Author: {response.author}")

        if response.body:
            print()
            print(response.body.decode())

    # Redirect responses (3x) - normally handled automatically
    elif is_redirect(status):
        print(f"Redirect: {status}")
        print(f"Location: {response.meta}")

    # Error responses (4x, 5x, 6x)
    elif is_error(status):
        print(f"Error: {status}")
        print(f"Message: {response.meta}")

    # Input required (1x)
    else:
        print(f"Input required: {status}")
        print(f"Prompt: {response.meta}")


async def main():
    async with ScrollClient(languages=["en"]) as client:
        # Try different URLs
        urls = [
            "scroll://localhost:5699/",
            "scroll://localhost:5699/about.scroll",
            "scroll://localhost:5699/nonexistent.scroll",
        ]

        for url in urls:
            await fetch_resource(client, url)
            print("-" * 40)


if __name__ == "__main__":
    asyncio.run(main())
```

## Step 3: Error Handling

Handle network and protocol errors gracefully.

Create `robust_client.py`:

```python
"""Robust Scroll client with error handling."""

import asyncio

from amatl import ScrollClient
from amatl.client import (
    ScrollClientError,
    ScrollConnectionError,
    ScrollTimeoutError,
    CertificateMismatchError,
    RedirectError,
    TLSError,
)


async def fetch_with_errors(url: str) -> None:
    """Fetch a URL with comprehensive error handling."""
    try:
        async with ScrollClient(
            languages=["en"],
            timeout=10.0,
            max_redirects=5,
        ) as client:
            response = await client.get(url)

            if response.is_success:
                print(f"Success: {len(response.body or b'')} bytes")
                print(response.body.decode()[:200])
            else:
                print(f"Server error: {response.status} - {response.meta}")

    except ScrollConnectionError as e:
        print(f"Connection failed: Could not connect to {e.hostname}:{e.port}")
        print(f"Cause: {e.cause}")

    except ScrollTimeoutError as e:
        print(f"Timeout: Request timed out after {e.timeout}s")

    except CertificateMismatchError as e:
        print(f"Certificate changed for {e.hostname}:{e.port}!")
        print(f"Expected: {e.expected_fingerprint[:32]}...")
        print(f"Received: {e.received_fingerprint[:32]}...")
        print("This could indicate a man-in-the-middle attack.")
        print(f"To trust the new certificate: amatl tofu trust {e.hostname}")

    except RedirectError as e:
        print(f"Redirect error: {e.reason}")
        print(f"URL: {e.url}")

    except TLSError as e:
        print(f"TLS error for {e.hostname}: {e.cause}")

    except ScrollClientError as e:
        print(f"Client error: {e}")


async def main():
    urls = [
        "scroll://localhost:5699/",
        "scroll://nonexistent.invalid/",
        "scroll://localhost:9999/",  # Wrong port
    ]

    for url in urls:
        print(f"\nFetching: {url}")
        await fetch_with_errors(url)


if __name__ == "__main__":
    asyncio.run(main())
```

## Step 4: Metadata Requests

Fetch resource metadata without downloading the full content.

Create `metadata_client.py`:

```python
"""Fetch metadata/abstracts from Scroll resources."""

import asyncio

from amatl import ScrollClient


async def main():
    async with ScrollClient(languages=["en"]) as client:
        url = "scroll://localhost:5699/about.scroll"

        # Fetch full content
        print("Full content request:")
        response = await client.get(url)
        if response.is_success:
            print(f"  Body size: {len(response.body or b'')} bytes")

        # Fetch metadata only
        print("\nMetadata request:")
        meta_response = await client.get_metadata(url)
        if meta_response.is_success:
            print(f"  Status: {meta_response.status}")
            print(f"  MIME Type: {meta_response.mime_type}")
            if meta_response.author:
                print(f"  Author: {meta_response.author}")
            if meta_response.publish_date:
                print(f"  Published: {meta_response.publish_date}")


if __name__ == "__main__":
    asyncio.run(main())
```

## Step 5: Process Scrolltext Content

Parse and work with scrolltext content programmatically.

Create `content_processor.py`:

```python
"""Fetch and process scrolltext content."""

import asyncio

from amatl import ScrollClient, parse_scrolltext


async def main():
    async with ScrollClient(languages=["en"]) as client:
        response = await client.get("scroll://localhost:5699/")

        if not response.is_success:
            print(f"Error: {response.status}")
            return

        # Parse the scrolltext content
        content = response.body.decode()
        doc = parse_scrolltext(content)

        # Extract information
        print(f"Title: {doc.title}")
        print(f"Total nodes: {len(doc.nodes)}")
        print(f"Headings: {len(doc.headings)}")
        print(f"Links: {len(doc.links)}")

        # List all links
        print("\nLinks in document:")
        for link in doc.links:
            relation = f" [{link.relation}]" if link.relation else ""
            text = link.text or link.url
            print(f"  => {link.url}{relation} {text}")

        # Convert to HTML
        print("\nAs HTML:")
        print(doc.to_html()[:500])


if __name__ == "__main__":
    asyncio.run(main())
```

## Step 6: Build a Simple Browser

Combine everything into a simple interactive browser.

Create `browser.py`:

```python
"""Simple interactive Scroll browser."""

import asyncio

from amatl import ScrollClient, parse_scrolltext
from amatl.client import ScrollClientError


class SimpleBrowser:
    def __init__(self):
        self.client = ScrollClient(languages=["en"])
        self.history: list[str] = []
        self.current_url: str | None = None
        self.current_doc = None

    async def go(self, url: str) -> None:
        """Navigate to a URL."""
        try:
            response = await self.client.get(url)

            if response.is_success:
                self.current_url = url
                self.history.append(url)

                content = response.body.decode() if response.body else ""
                self.current_doc = parse_scrolltext(content)

                self.display()
            else:
                print(f"Error: {response.status} - {response.meta}")

        except ScrollClientError as e:
            print(f"Error: {e}")

    def display(self) -> None:
        """Display the current document."""
        if not self.current_doc:
            return

        print(f"\n{'=' * 60}")
        print(f"URL: {self.current_url}")
        print(f"{'=' * 60}\n")

        # Display as plain text
        print(self.current_doc.to_plain())

        # Show link numbers
        if self.current_doc.links:
            print(f"\n{'─' * 40}")
            print("Links:")
            for i, link in enumerate(self.current_doc.links, 1):
                text = link.text or link.url
                print(f"  [{i}] {text}")

    async def select_link(self, number: int) -> None:
        """Follow a link by number."""
        if not self.current_doc or not self.current_doc.links:
            print("No links available")
            return

        if number < 1 or number > len(self.current_doc.links):
            print(f"Invalid link number: {number}")
            return

        link = self.current_doc.links[number - 1]
        url = link.url

        # Handle relative URLs
        if url.startswith("/") and self.current_url:
            # Extract host from current URL
            parts = self.current_url.split("/")
            base = "/".join(parts[:3])
            url = base + url

        await self.go(url)

    async def run(self) -> None:
        """Run the interactive browser."""
        print("Simple Scroll Browser")
        print("Commands: go <url>, <number>, back, quit")
        print()

        async with self.client:
            while True:
                try:
                    cmd = input("> ").strip()
                except (EOFError, KeyboardInterrupt):
                    break

                if not cmd:
                    continue

                if cmd == "quit":
                    break

                if cmd == "back":
                    if len(self.history) > 1:
                        self.history.pop()
                        url = self.history.pop()
                        await self.go(url)
                    else:
                        print("No history")
                    continue

                if cmd.startswith("go "):
                    url = cmd[3:].strip()
                    await self.go(url)
                    continue

                if cmd.isdigit():
                    await self.select_link(int(cmd))
                    continue

                print(f"Unknown command: {cmd}")


async def main():
    browser = SimpleBrowser()
    await browser.run()


if __name__ == "__main__":
    asyncio.run(main())
```

Run it:

```bash
uv run python browser.py
```

Then try:

```
> go scroll://localhost:5699/
> 1
> back
> quit
```

## What You've Learned

In this tutorial, you:

- [x] Created a basic async client
- [x] Handled different response types
- [x] Implemented error handling
- [x] Fetched metadata without full content
- [x] Processed scrolltext programmatically
- [x] Built an interactive browser

## Next Steps

- **[Working with Scrolltext](working-with-scrolltext.md)** - Deep dive into content processing
- **[Manage Certificates](../how-to/manage-certificates.md)** - Advanced TOFU management
- **[Client API Reference](../reference/api/client.md)** - Complete API documentation
