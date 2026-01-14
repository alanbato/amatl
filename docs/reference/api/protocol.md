# Protocol API

API reference for core protocol types.

## ScrollRequest

Represents a Scroll protocol request.

```python
from amatl import ScrollRequest
```

### Constructor

```python
ScrollRequest(
    url: str,
    languages: tuple[LanguageTag, ...] = (),
    is_metadata_request: bool = False,
)
```

### Class Methods

#### `from_line(line: str) -> ScrollRequest`

Parse request from wire format.

```python
request = ScrollRequest.from_line("scroll://example.net/ en-US,fr")
```

### Properties

| Property | Type | Description |
|----------|------|-------------|
| `url` | str | Request URL |
| `languages` | tuple[LanguageTag, ...] | Language preferences |
| `is_metadata_request` | bool | Whether this is a metadata request |
| `primary_language` | LanguageTag \| None | First language preference |

### Methods

#### `to_bytes() -> bytes`

Serialize request to wire format.

```python
data = request.to_bytes()
```

---

## ScrollResponse

Represents a Scroll protocol response.

```python
from amatl import ScrollResponse
```

### Class Methods

#### `success(status: StatusCode, mime_type: str, **kwargs) -> ScrollResponse`

Create a success response.

```python
response = ScrollResponse.success(
    StatusCode.SUCCESS_DEFAULT,
    "text/scroll",
    author="Alice",
    body=b"# Hello",
)
```

#### `error(status: StatusCode, message: str) -> ScrollResponse`

Create an error response.

```python
response = ScrollResponse.error(
    StatusCode.NOT_FOUND,
    "Resource not found",
)
```

#### `redirect(status: StatusCode, url: str) -> ScrollResponse`

Create a redirect response.

```python
response = ScrollResponse.redirect(
    StatusCode.REDIRECT_TEMPORARY,
    "scroll://example.net/new-location",
)
```

#### `from_bytes(data: bytes) -> ScrollResponse`

Parse response from wire format.

```python
response = ScrollResponse.from_bytes(data)
```

### Properties

| Property | Type | Description |
|----------|------|-------------|
| `status` | StatusCode | Response status code |
| `meta` | str | Status line metadata |
| `body` | bytes \| None | Response body |
| `mime_type` | str \| None | Content MIME type |
| `author` | str \| None | Content author |
| `publish_date` | str \| None | Publication date |
| `modification_date` | str \| None | Modification date |

### Computed Properties

| Property | Type | Description |
|----------|------|-------------|
| `is_success` | bool | True if status is 2x |
| `is_redirect` | bool | True if status is 3x |
| `is_error` | bool | True if status is 4x, 5x, 6x |
| `redirect_url` | str \| None | Redirect target URL |

---

## StatusCode

Enumeration of all status codes.

```python
from amatl import StatusCode
```

### Values

```python
# Input (1x)
StatusCode.INPUT
StatusCode.SENSITIVE_INPUT

# Success (2x)
StatusCode.SUCCESS_DEFAULT
StatusCode.SUCCESS_PHILOSOPHY
StatusCode.SUCCESS_RELIGION
StatusCode.SUCCESS_SOCIAL
StatusCode.SUCCESS_RESERVED
StatusCode.SUCCESS_SCIENCE
StatusCode.SUCCESS_TECHNOLOGY
StatusCode.SUCCESS_ARTS
StatusCode.SUCCESS_LITERATURE
StatusCode.SUCCESS_HISTORY

# Redirect (3x)
StatusCode.REDIRECT_TEMPORARY
StatusCode.REDIRECT_PERMANENT

# Temporary Failure (4x)
StatusCode.TEMPORARY_FAILURE
StatusCode.SERVER_UNAVAILABLE
StatusCode.CGI_ERROR
StatusCode.PROXY_ERROR
StatusCode.SLOW_DOWN

# Permanent Failure (5x)
StatusCode.PERMANENT_FAILURE
StatusCode.NOT_FOUND
StatusCode.GONE
StatusCode.PROXY_REQUEST_REFUSED
StatusCode.BAD_REQUEST

# Client Certificate (6x)
StatusCode.CLIENT_CERTIFICATE_REQUIRED
StatusCode.CERTIFICATE_NOT_AUTHORIZED
StatusCode.CERTIFICATE_NOT_VALID
```

### Usage

```python
status = StatusCode.SUCCESS_DEFAULT
code = int(status)  # 20
```

---

## Status Helper Functions

```python
from amatl import (
    is_success,
    is_redirect,
    is_error,
    is_input,
    interpret_status,
)
```

### `is_success(status: StatusCode) -> bool`

Check if status indicates success (2x).

### `is_redirect(status: StatusCode) -> bool`

Check if status indicates redirect (3x).

### `is_error(status: StatusCode) -> bool`

Check if status indicates error (4x, 5x, 6x).

### `is_input(status: StatusCode) -> bool`

Check if status indicates input required (1x).

### `interpret_status(status: StatusCode) -> str`

Get human-readable status description.

```python
interpret_status(StatusCode.NOT_FOUND)  # "Not Found"
```

---

## LanguageTag

BCP47 language tag.

```python
from amatl import LanguageTag
```

### Properties

| Property | Type | Description |
|----------|------|-------------|
| `language` | str | Primary language (e.g., "en") |
| `region` | str \| None | Region code (e.g., "US") |
| `tag` | str | Full tag (e.g., "en-US") |

### Class Methods

#### `parse(tag: str) -> LanguageTag`

Parse a BCP47 tag string.

```python
lang = LanguageTag.parse("en-US")
lang.language  # "en"
lang.region    # "US"
```

---

## `parse_language_list`

Parse comma-separated language list.

```python
from amatl import parse_language_list

languages = parse_language_list("en-US,fr,de")
# Returns tuple of LanguageTag objects
```

---

## Protocol Constants

```python
from amatl import (
    DEFAULT_PORT,         # 5699
    REQUEST_TIMEOUT,      # 30.0
    MAX_REQUEST_SIZE,     # 1024
    CRLF,                # b"\r\n"
    MIME_TYPE_SCROLLTEXT, # "text/scroll"
    MIME_TYPE_PLAIN_TEXT, # "text/plain"
)
```

---

## URL Utilities

```python
from amatl import (
    parse_url,
    normalize_url,
    build_url,
    is_scroll_url,
    ParsedURL,
)
```

### `parse_url(url: str) -> ParsedURL`

Parse a Scroll URL.

```python
parsed = parse_url("scroll://example.net:5700/path")
parsed.hostname  # "example.net"
parsed.port      # 5700
parsed.path      # "/path"
```

### `normalize_url(url: str) -> str`

Normalize a URL (lowercase host, default port, etc.).

### `build_url(hostname: str, port: int, path: str) -> str`

Build a Scroll URL from components.

### `is_scroll_url(url: str) -> bool`

Check if string is a valid Scroll URL.

---

## ParsedURL

Parsed URL components.

```python
from amatl import ParsedURL
```

### Properties

| Property | Type | Description |
|----------|------|-------------|
| `scheme` | str | URL scheme ("scroll") |
| `hostname` | str | Host name |
| `port` | int | Port number |
| `path` | str | Request path |
| `query` | str \| None | Query string |

---

## Content Types

```python
from amatl import (
    parse_scrolltext,
    ScrolltextDocument,
    ScrolltextParser,
)

from amatl.content import (
    Heading,
    Paragraph,
    Link,
    CodeBlock,
    Quote,
    ListItem,
    ThematicBreak,
    LinkRelation,
    LinkRelationType,
    LinkSentiment,
)
```

See [Scrolltext Reference](../scrolltext.md) for content API details.
