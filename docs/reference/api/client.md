# Client API

API reference for the Scroll client.

## ScrollClient

High-level async client for making Scroll requests.

```python
from amatl import ScrollClient
```

### Constructor

```python
ScrollClient(
    languages: list[str] | None = None,
    tofu_db: TOFUDatabase | None = None,
    tofu_db_path: Path | None = None,
    timeout: float = 30.0,
    max_redirects: int = 5,
    auto_trust: bool = True,
)
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `languages` | list[str] \| None | `["en"]` | BCP47 language preferences |
| `tofu_db` | TOFUDatabase \| None | None | Pre-configured TOFU database |
| `tofu_db_path` | Path \| None | `~/.amatl/tofu.db` | Path to TOFU database |
| `timeout` | float | `30.0` | Request timeout in seconds |
| `max_redirects` | int | `5` | Maximum redirects to follow |
| `auto_trust` | bool | `True` | Auto-trust certificates on first use |

### Methods

#### `get(url: str) -> ScrollResponse`

Fetch a resource from a Scroll server.

```python
async with ScrollClient() as client:
    response = await client.get("scroll://example.net/")
```

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `url` | str | Scroll URL to fetch |

**Returns:** `ScrollResponse`

**Raises:**

- `ScrollConnectionError` - Connection failed
- `ScrollTimeoutError` - Request timed out
- `CertificateMismatchError` - TOFU verification failed
- `RedirectError` - Too many redirects or loop
- `ScrollProtocolError` - Invalid server response
- `ValueError` - Invalid URL

#### `get_metadata(url: str) -> ScrollResponse`

Fetch resource metadata without full content.

```python
response = await client.get_metadata("scroll://example.net/article")
```

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `url` | str | Scroll URL to fetch metadata for |

**Returns:** `ScrollResponse`

**Raises:** Same as `get()`

### Properties

| Property | Type | Description |
|----------|------|-------------|
| `languages` | tuple[LanguageTag, ...] | Configured language preferences |
| `tofu_db` | TOFUDatabase | TOFU database instance |
| `timeout` | float | Request timeout |
| `max_redirects` | int | Maximum redirects |
| `auto_trust` | bool | Auto-trust setting |

### Context Manager

```python
async with ScrollClient(languages=["en"]) as client:
    response = await client.get(url)
# Client cleaned up automatically
```

### Example

```python
import asyncio
from amatl import ScrollClient

async def main():
    async with ScrollClient(
        languages=["en-US", "en"],
        timeout=30.0,
        max_redirects=5,
    ) as client:
        # Fetch content
        response = await client.get("scroll://example.net/")

        if response.is_success:
            print(f"Content-Type: {response.mime_type}")
            print(response.body.decode())

        # Fetch metadata
        meta = await client.get_metadata("scroll://example.net/article")
        print(f"Author: {meta.author}")

asyncio.run(main())
```

---

## Exceptions

All client exceptions inherit from `ScrollClientError`.

### ScrollClientError

Base exception for all client errors.

```python
from amatl.client import ScrollClientError
```

### ScrollConnectionError

Connection to server failed.

```python
from amatl.client import ScrollConnectionError
```

**Attributes:**

| Attribute | Type | Description |
|-----------|------|-------------|
| `hostname` | str | Target hostname |
| `port` | int | Target port |
| `cause` | Exception | Underlying exception |

### ScrollTimeoutError

Request timed out.

```python
from amatl.client import ScrollTimeoutError
```

**Attributes:**

| Attribute | Type | Description |
|-----------|------|-------------|
| `timeout` | float | Timeout value in seconds |
| `phase` | str | Phase when timeout occurred |

### CertificateMismatchError

Server certificate doesn't match stored fingerprint.

```python
from amatl.client import CertificateMismatchError
```

**Attributes:**

| Attribute | Type | Description |
|-----------|------|-------------|
| `hostname` | str | Server hostname |
| `port` | int | Server port |
| `expected_fingerprint` | str | Stored fingerprint |
| `received_fingerprint` | str | Received fingerprint |

### RedirectError

Redirect handling failed.

```python
from amatl.client import RedirectError
```

**Attributes:**

| Attribute | Type | Description |
|-----------|------|-------------|
| `url` | str | URL that caused error |
| `reason` | str | Error description |
| `redirect_count` | int | Number of redirects followed |

### TLSError

TLS/SSL error occurred.

```python
from amatl.client import TLSError
```

**Attributes:**

| Attribute | Type | Description |
|-----------|------|-------------|
| `hostname` | str | Server hostname |
| `cause` | Exception | Underlying exception |

### ScrollProtocolError

Invalid server response.

```python
from amatl.client import ScrollProtocolError
```

**Attributes:**

| Attribute | Type | Description |
|-----------|------|-------------|
| `message` | str | Error description |

---

## Error Handling Example

```python
from amatl import ScrollClient
from amatl.client import (
    ScrollClientError,
    ScrollConnectionError,
    ScrollTimeoutError,
    CertificateMismatchError,
    RedirectError,
)

async def fetch_safely(url: str) -> str | None:
    try:
        async with ScrollClient() as client:
            response = await client.get(url)
            if response.is_success:
                return response.body.decode()
            return None

    except ScrollConnectionError as e:
        print(f"Cannot connect to {e.hostname}:{e.port}")

    except ScrollTimeoutError as e:
        print(f"Timeout after {e.timeout}s")

    except CertificateMismatchError as e:
        print(f"Certificate changed for {e.hostname}")
        print(f"Run: amatl tofu trust {e.hostname}")

    except RedirectError as e:
        print(f"Redirect error: {e.reason}")

    except ScrollClientError as e:
        print(f"Client error: {e}")

    return None
```
