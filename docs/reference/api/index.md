# API Reference

Python API documentation for Amatl.

## Modules

<div class="grid cards" markdown>

-   :material-download: **[Client](client.md)**

    ---

    Async client for making Scroll requests

    - `ScrollClient` - High-level client
    - Exception classes
    - TOFU verification

-   :material-server: **[Server](server.md)**

    ---

    Server implementation

    - `ScrollServer` - Main server class
    - `ServerConfig` - Configuration
    - Handlers and routing

-   :material-protocol: **[Protocol](protocol.md)**

    ---

    Core protocol types

    - `ScrollRequest` / `ScrollResponse`
    - `StatusCode` - Status codes
    - `LanguageTag` - Language handling

</div>

## Quick Import Reference

### Common Imports

```python
# Core types
from amatl import (
    ScrollClient,
    ScrollRequest,
    ScrollResponse,
    StatusCode,
    LanguageTag,
)

# Content processing
from amatl import (
    parse_scrolltext,
    ScrolltextDocument,
)

# Server
from amatl.server import (
    ScrollServer,
    ServerConfig,
)

# Client exceptions
from amatl.client import (
    ScrollClientError,
    ScrollConnectionError,
    ScrollTimeoutError,
    CertificateMismatchError,
)
```

### Helper Functions

```python
from amatl import (
    # Status code helpers
    is_success,
    is_redirect,
    is_error,
    is_input,
    interpret_status,

    # URL utilities
    parse_url,
    normalize_url,
    build_url,
    is_scroll_url,
)
```

## Module Structure

```
amatl/
├── __init__.py          # Public API exports
├── client/
│   ├── client.py        # ScrollClient
│   ├── exceptions.py    # Exception classes
│   └── protocol.py      # Low-level protocol
├── server/
│   ├── server.py        # ScrollServer
│   ├── config.py        # ServerConfig
│   ├── router.py        # URL routing
│   ├── handler.py       # Request handlers
│   └── catalog.py       # Content categories
├── protocol/
│   ├── request.py       # ScrollRequest
│   ├── response.py      # ScrollResponse
│   ├── status.py        # StatusCode
│   └── language.py      # LanguageTag
├── content/
│   └── scrolltext.py    # Parser and AST
└── utils/
    └── url.py           # URL utilities
```
