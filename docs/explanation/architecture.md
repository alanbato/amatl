# Architecture

This article explains Amatl's internal architecture, design patterns, and how the components fit together.

## Overview

Amatl is organized into four main packages:

```
amatl/
├── protocol/   # Core protocol types
├── client/     # Async client implementation
├── server/     # Server implementation
├── content/    # Scrolltext parser
└── utils/      # Shared utilities
```

## Protocol Layer

The `protocol` package defines the core data types that both client and server use.

### Request/Response

```
┌─────────────────┐
│  ScrollRequest  │
├─────────────────┤
│ url             │
│ languages       │
│ is_metadata     │
└─────────────────┘

┌─────────────────┐
│ ScrollResponse  │
├─────────────────┤
│ status          │
│ meta            │
│ body            │
│ mime_type       │
│ author          │
│ dates           │
└─────────────────┘
```

These are immutable dataclasses with serialization methods.

### Status Codes

`StatusCode` is an enum covering all valid status codes. Helper functions (`is_success`, `is_error`, etc.) provide convenient checking.

### Language Tags

`LanguageTag` parses and represents BCP47 language tags with validation.

## Client Architecture

The client uses Python's asyncio with the Protocol/Transport pattern.

### Component Diagram

```
┌──────────────────────────────────────────────────┐
│                  ScrollClient                     │
│  (High-level API, redirect following, TOFU)      │
├──────────────────────────────────────────────────┤
│              ScrollClientProtocol                 │
│  (asyncio.Protocol, wire format handling)        │
├──────────────────────────────────────────────────┤
│                 asyncio Transport                 │
│  (TLS connection management)                     │
├──────────────────────────────────────────────────┤
│                    TLS Socket                    │
└──────────────────────────────────────────────────┘
```

### ScrollClient

High-level client that:

- Creates connections per request
- Handles TOFU certificate verification
- Follows redirects with loop detection
- Parses responses into `ScrollResponse` objects

### ScrollClientProtocol

Low-level asyncio Protocol that:

- Sends request on connection
- Buffers incoming data
- Parses response format
- Signals completion via Future

### TOFU Integration

Certificate verification uses `tlacacoca` library:

```
┌─────────────────┐     ┌─────────────────┐
│  ScrollClient   │────▶│   TOFUDatabase  │
└─────────────────┘     └─────────────────┘
        │                       │
        │                       ▼
        │               ┌─────────────────┐
        │               │  SQLite Store   │
        │               │ ~/.amatl/tofu.db│
        │               └─────────────────┘
        ▼
┌─────────────────┐
│  TLS Context    │
│ (CERT_NONE +    │
│  manual verify) │
└─────────────────┘
```

## Server Architecture

The server also uses asyncio Protocol/Transport with a routing layer.

### Component Diagram

```
┌──────────────────────────────────────────────────┐
│                  ScrollServer                     │
│  (Server lifecycle, configuration)               │
├──────────────────────────────────────────────────┤
│              ScrollServerProtocol                 │
│  (Connection handling, request parsing)          │
├──────────────────────────────────────────────────┤
│                     Router                        │
│  (Pattern matching, handler dispatch)            │
├──────────────────────────────────────────────────┤
│                    Handlers                       │
│  (StaticFileHandler, custom handlers)            │
└──────────────────────────────────────────────────┘
```

### ScrollServer

Main server class that:

- Manages server lifecycle (start/stop)
- Creates TLS context
- Spawns Protocol instances per connection

### ScrollServerProtocol

Connection handler that:

- Parses incoming requests
- Creates `RequestContext` with connection info
- Routes to handler
- Sends response

### Router

URL routing with:

- Glob pattern matching
- Priority-based route selection
- Default catch-all routes

```python
router.add_route("/api/**", api_handler, priority=10)
router.add_route("/**", static_handler, priority=-10)
```

### Static File Handler

Default handler for serving files:

```
Request: /article.scroll (languages: fr,en)
         │
         ▼
┌─────────────────────────────────────────┐
│           StaticFileHandler             │
├─────────────────────────────────────────┤
│ 1. Extract path from URL                │
│ 2. Language negotiation                 │
│    - Try article.fr.scroll              │
│    - Try article.en.scroll              │
│    - Try article.scroll                 │
│ 3. Content categorization               │
│ 4. Build response                       │
└─────────────────────────────────────────┘
         │
         ▼
Response: 20 text/scroll (fr version)
```

### Content Catalog

Maps paths to UDC categories:

```python
catalog = ContentCatalog()
catalog.add_rule(CategoryRule("/science/**", 5))

category = catalog.categorize("/science/physics/")  # 5
# Results in status code 25 (20 + 5)
```

## Content Processing

The `content` package handles scrolltext parsing.

### Parser Architecture

```
Input Text
    │
    ▼
┌─────────────────┐
│ ScrolltextParser│
│ (Line-by-line)  │
├─────────────────┤
│ parse_line()    │──▶ ScrolltextNode
│ parse_document()│──▶ ScrolltextDocument
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ ScrolltextDoc   │
├─────────────────┤
│ .nodes          │
│ .title          │
│ .links          │
│ .to_html()      │
│ .to_gemtext()   │
│ .to_plain()     │
└─────────────────┘
```

### Node Types

Each line type produces a specific node:

```
# Heading      →  Heading(level, text)
Text           →  Paragraph(text)
=> url text    →  Link(url, text, relation)
> quote        →  Quote(text)
* item         →  ListItem(text, level, ordered)
```code```     →  CodeBlock(content, tag)
---            →  ThematicBreak()
```

### Inline Parsing

Paragraph text is further parsed for inline markup:

```
"Hello *world* today"
    │
    ▼
[TextSpan("Hello "),
 TextSpan("world", strong=True),
 TextSpan(" today")]
```

## Design Patterns

### Async Context Managers

Both client and server support `async with`:

```python
async with ScrollClient() as client:
    response = await client.get(url)

async with ScrollServer(config) as server:
    await server.serve_forever()
```

### Dataclasses

Immutable data types for protocol objects:

```python
@dataclass(frozen=True)
class RequestContext:
    client_ip: str
    client_port: int
    ...
```

### Factory Methods

Response construction via class methods:

```python
ScrollResponse.success(status, mime_type, body=body)
ScrollResponse.error(status, message)
ScrollResponse.redirect(status, url)
```

### Protocol/Transport

asyncio's low-level pattern for network I/O:

- `Protocol` handles data events
- `Transport` manages the connection
- Enables fine-grained control

## Extension Points

### Custom Handlers

Implement the `RequestHandler` protocol:

```python
async def my_handler(
    request: ScrollRequest,
    context: RequestContext
) -> ScrollResponse:
    ...

router.add_route("/custom/**", my_handler)
```

### Custom Routers

Replace the default router:

```python
router = Router()
# Configure routes...
server = ScrollServer(config, router=router)
```

### Custom TOFU Database

Provide your own database:

```python
db = TOFUDatabase(custom_path)
client = ScrollClient(tofu_db=db)
```

## Error Handling

### Client Errors

Hierarchical exception structure:

```
ScrollClientError (base)
├── ScrollConnectionError
├── ScrollTimeoutError
├── TLSError
├── CertificateMismatchError
├── RedirectError
└── ScrollProtocolError
```

### Server Errors

Errors are caught and converted to responses:

```python
try:
    return await handler(request, context)
except Exception:
    return ScrollResponse.error(
        StatusCode.TEMPORARY_FAILURE,
        "Internal server error"
    )
```

## See Also

- [Security Model](security-model.md) - Security design
- [Server API](../reference/api/server.md) - Server API reference
- [Client API](../reference/api/client.md) - Client API reference
