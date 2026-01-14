# Status Codes

Complete reference for Scroll protocol status codes.

## Status Code Ranges

| Range | Category | Description |
|-------|----------|-------------|
| 10-19 | Input | Client input required |
| 20-29 | Success | Request successful |
| 30-39 | Redirect | Resource moved |
| 40-49 | Temporary Failure | Temporary server error |
| 50-59 | Permanent Failure | Permanent error |
| 60-69 | Client Certificate | Certificate required |

## Input (1x)

Request requires client input.

| Code | Name | Description |
|------|------|-------------|
| 10 | INPUT | Generic input request |
| 11 | SENSITIVE_INPUT | Sensitive input (hidden) |

**Response format:** Status line contains input prompt.

**Client action:** Prompt user for input, re-request with input in URL query.

## Success (2x)

Request completed successfully. The category number indicates content classification.

| Code | Name | UDC Category |
|------|------|--------------|
| 20 | SUCCESS_DEFAULT | Generalities, computer science |
| 21 | SUCCESS_PHILOSOPHY | Philosophy, psychology |
| 22 | SUCCESS_RELIGION | Religion, theology |
| 23 | SUCCESS_SOCIAL | Social sciences |
| 24 | SUCCESS_RESERVED | (Reserved) |
| 25 | SUCCESS_SCIENCE | Natural sciences, mathematics |
| 26 | SUCCESS_TECHNOLOGY | Technology, medicine |
| 27 | SUCCESS_ARTS | Arts, recreation |
| 28 | SUCCESS_LITERATURE | Literature, linguistics |
| 29 | SUCCESS_HISTORY | History, geography |

**Response format:**
```
2x <mime-type>[;<author>[;<pub-date>[;<mod-date>]]]
<optional headers>

<body>
```

**Example:**
```
20 text/scroll;Alice;2024-01-15
# Welcome

This is the content.
```

## Redirect (3x)

Resource has moved.

| Code | Name | Description |
|------|------|-------------|
| 30 | REDIRECT_TEMPORARY | Temporary redirect |
| 31 | REDIRECT_PERMANENT | Permanent redirect |

**Response format:** Status line contains new URL.

**Client action:** Follow redirect to new URL.

## Temporary Failure (4x)

Temporary server-side error. Client may retry.

| Code | Name | Description |
|------|------|-------------|
| 40 | TEMPORARY_FAILURE | Generic temporary failure |
| 41 | SERVER_UNAVAILABLE | Server temporarily unavailable |
| 42 | CGI_ERROR | CGI process error |
| 43 | PROXY_ERROR | Proxy request failed |
| 44 | SLOW_DOWN | Rate limiting, retry later |

**Response format:** Status line contains error message.

**Client action:** May retry after delay.

## Permanent Failure (5x)

Permanent error. Client should not retry.

| Code | Name | Description |
|------|------|-------------|
| 50 | PERMANENT_FAILURE | Generic permanent failure |
| 51 | NOT_FOUND | Resource not found |
| 52 | GONE | Resource permanently removed |
| 53 | PROXY_REQUEST_REFUSED | Proxy refuses request |
| 59 | BAD_REQUEST | Malformed request |

**Response format:** Status line contains error message.

**Client action:** Do not retry with same request.

## Client Certificate (6x)

Client certificate required or invalid.

| Code | Name | Description |
|------|------|-------------|
| 60 | CLIENT_CERTIFICATE_REQUIRED | Certificate needed |
| 61 | CERTIFICATE_NOT_AUTHORIZED | Certificate not authorized |
| 62 | CERTIFICATE_NOT_VALID | Certificate invalid |

**Response format:** Status line contains requirement description.

**Client action:** Provide valid client certificate.

## Python API

### StatusCode Enum

```python
from amatl import StatusCode

# Access status codes
StatusCode.SUCCESS_DEFAULT      # 20
StatusCode.NOT_FOUND           # 51
StatusCode.REDIRECT_TEMPORARY  # 30

# Get integer value
int(StatusCode.SUCCESS_DEFAULT)  # 20
```

### Helper Functions

```python
from amatl import (
    is_success,
    is_redirect,
    is_error,
    is_input,
    interpret_status,
)

status = StatusCode.SUCCESS_DEFAULT

# Check status type
is_success(status)   # True
is_redirect(status)  # False
is_error(status)     # False
is_input(status)     # False

# Get human-readable description
interpret_status(status)  # "Success (Generalities)"
```

### Response Properties

```python
response = await client.get(url)

# Check response type
response.is_success    # True if 2x
response.is_redirect   # True if 3x
response.is_error      # True if 4x, 5x, or 6x

# Get redirect URL (for 3x responses)
response.redirect_url  # URL string or None
```

## Status Code Constants

```python
from amatl.protocol import (
    STATUS_INPUT,             # 10
    STATUS_SUCCESS,           # 20
    STATUS_REDIRECT,          # 30
    STATUS_TEMPORARY_FAILURE, # 40
    STATUS_PERMANENT_FAILURE, # 50
    STATUS_CLIENT_CERT,       # 60
)
```

## Complete Status Code Table

| Code | Constant | Description |
|------|----------|-------------|
| 10 | `INPUT` | Input required |
| 11 | `SENSITIVE_INPUT` | Sensitive input required |
| 20 | `SUCCESS_DEFAULT` | Success (generalities) |
| 21 | `SUCCESS_PHILOSOPHY` | Success (philosophy) |
| 22 | `SUCCESS_RELIGION` | Success (religion) |
| 23 | `SUCCESS_SOCIAL` | Success (social sciences) |
| 24 | `SUCCESS_RESERVED` | Success (reserved) |
| 25 | `SUCCESS_SCIENCE` | Success (natural sciences) |
| 26 | `SUCCESS_TECHNOLOGY` | Success (technology) |
| 27 | `SUCCESS_ARTS` | Success (arts) |
| 28 | `SUCCESS_LITERATURE` | Success (literature) |
| 29 | `SUCCESS_HISTORY` | Success (history) |
| 30 | `REDIRECT_TEMPORARY` | Temporary redirect |
| 31 | `REDIRECT_PERMANENT` | Permanent redirect |
| 40 | `TEMPORARY_FAILURE` | Temporary failure |
| 41 | `SERVER_UNAVAILABLE` | Server unavailable |
| 42 | `CGI_ERROR` | CGI error |
| 43 | `PROXY_ERROR` | Proxy error |
| 44 | `SLOW_DOWN` | Rate limited |
| 50 | `PERMANENT_FAILURE` | Permanent failure |
| 51 | `NOT_FOUND` | Not found |
| 52 | `GONE` | Gone |
| 53 | `PROXY_REQUEST_REFUSED` | Proxy refused |
| 59 | `BAD_REQUEST` | Bad request |
| 60 | `CLIENT_CERTIFICATE_REQUIRED` | Certificate required |
| 61 | `CERTIFICATE_NOT_AUTHORIZED` | Not authorized |
| 62 | `CERTIFICATE_NOT_VALID` | Invalid certificate |
