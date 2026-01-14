# Server API

API reference for the Scroll server.

## ScrollServer

High-level Scroll protocol server.

```python
from amatl.server import ScrollServer
```

### Constructor

```python
ScrollServer(
    config: ServerConfig,
    router: Router | None = None,
)
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `config` | ServerConfig | Required | Server configuration |
| `router` | Router \| None | None | Custom router (default creates static file handler) |

### Methods

#### `start() -> None`

Start the server.

```python
await server.start()
```

**Raises:**

- `ValueError` - Invalid configuration
- `OSError` - Port already in use

#### `stop() -> None`

Stop the server.

```python
await server.stop()
```

#### `serve_forever() -> None`

Start server and run until interrupted.

```python
await server.serve_forever()
```

### Properties

| Property | Type | Description |
|----------|------|-------------|
| `config` | ServerConfig | Server configuration |
| `router` | Router | URL router |
| `is_serving` | bool | Whether server is running |

### Context Manager

```python
async with ScrollServer(config) as server:
    await server.serve_forever()
# Server stopped automatically
```

### Example

```python
import asyncio
from pathlib import Path
from amatl.server import ScrollServer, ServerConfig

async def main():
    config = ServerConfig(
        hostname="localhost",
        port=5699,
        document_root=Path("./public"),
    )

    server = ScrollServer(config)

    try:
        await server.serve_forever()
    except KeyboardInterrupt:
        pass

asyncio.run(main())
```

---

## ServerConfig

Server configuration dataclass.

```python
from amatl.server import ServerConfig
```

### Constructor

```python
ServerConfig(
    hostname: str = "localhost",
    port: int = 5699,
    cert_path: Path | None = None,
    key_path: Path | None = None,
    document_root: Path = Path("./public"),
    default_language: str = "en",
    enable_directory_listing: bool = False,
    category_rules: list[CategoryRule] = [],
    timeout: float = 30.0,
    max_request_size: int = 1024,
)
```

### Class Methods

#### `from_toml(path: Path) -> ServerConfig`

Load configuration from TOML file.

```python
config = ServerConfig.from_toml(Path("server.toml"))
```

### Instance Methods

#### `validate() -> None`

Validate configuration.

```python
config.validate()  # Raises ValueError if invalid
```

---

## Router

URL routing for request handling.

```python
from amatl.server import Router
```

### Constructor

```python
Router()
```

### Methods

#### `add_route(pattern: str, handler: RequestHandler, priority: int = 0) -> None`

Add a route.

```python
router.add_route("/api/**", api_handler, priority=10)
router.add_route("/**", static_handler, priority=-10)
```

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `pattern` | str | Glob pattern to match |
| `handler` | RequestHandler | Handler for matched requests |
| `priority` | int | Higher = matched first |

#### `route(request: ScrollRequest, context: RequestContext) -> ScrollResponse`

Route a request to appropriate handler.

```python
response = await router.route(request, context)
```

---

## StaticFileHandler

Handler for serving static files.

```python
from amatl.server import StaticFileHandler
```

### Constructor

```python
StaticFileHandler(
    document_root: Path,
    default_language: str = "en",
    catalog: ContentCatalog | None = None,
)
```

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `document_root` | Path | Root directory for files |
| `default_language` | str | Default language |
| `catalog` | ContentCatalog \| None | Content categorization |

---

## ContentCatalog

Content category management.

```python
from amatl.server import ContentCatalog, CategoryRule
```

### Constructor

```python
ContentCatalog()
```

### Class Methods

#### `with_defaults() -> ContentCatalog`

Create catalog with default rules.

```python
catalog = ContentCatalog.with_defaults()
```

### Instance Methods

#### `add_rule(rule: CategoryRule) -> None`

Add a category rule.

```python
catalog.add_rule(CategoryRule("/science/**", 5))
```

#### `categorize(path: str) -> int`

Get category for a path.

```python
category = catalog.categorize("/science/physics/")  # 5
```

---

## CategoryRule

Category mapping rule.

```python
from amatl.server import CategoryRule
```

### Constructor

```python
CategoryRule(
    pattern: str,
    category_value: int,
)
```

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `pattern` | str | Glob pattern |
| `category_value` | int | UDC category (0-9) |

---

## RequestContext

Request context information.

```python
from amatl.server import RequestContext
```

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `client_ip` | str | Client IP address |
| `client_port` | int | Client port |
| `client_cert_fingerprint` | str \| None | Client certificate fingerprint |
| `server_hostname` | str | Server hostname from SNI |

---

## run_server

Convenience function to run a server.

```python
from amatl.server import run_server

await run_server(config)
```

---

## Complete Example

```python
import asyncio
from pathlib import Path
from amatl.server import (
    ScrollServer,
    ServerConfig,
    Router,
    StaticFileHandler,
    ContentCatalog,
    CategoryRule,
)

async def main():
    # Create content catalog
    catalog = ContentCatalog.with_defaults()
    catalog.add_rule(CategoryRule("/science/**", 5))
    catalog.add_rule(CategoryRule("/arts/**", 7))

    # Create static file handler
    handler = StaticFileHandler(
        document_root=Path("./public"),
        default_language="en",
        catalog=catalog,
    )

    # Create router
    router = Router()
    router.add_route("/**", handler)

    # Create configuration
    config = ServerConfig(
        hostname="localhost",
        port=5699,
        document_root=Path("./public"),
    )

    # Create and run server
    server = ScrollServer(config, router=router)
    await server.serve_forever()

asyncio.run(main())
```
