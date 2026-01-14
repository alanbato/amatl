# Configuration Reference

Complete reference for Amatl server configuration.

## Configuration File Format

Amatl uses TOML for configuration files.

### Complete Example

```toml
[server]
hostname = "example.com"
port = 5699
cert_path = "/etc/ssl/scroll/cert.pem"
key_path = "/etc/ssl/scroll/key.pem"
timeout = 30.0

[content]
document_root = "/var/www/scroll"
default_language = "en"
enable_directory_listing = false

[categories]
"/science/**" = 5
"/tech/**" = 6
"/arts/**" = 7
"/literature/**" = 8
"/history/**" = 9
```

## Server Section

Network and TLS configuration.

```toml
[server]
hostname = "localhost"
port = 5699
cert_path = "/path/to/cert.pem"
key_path = "/path/to/key.pem"
timeout = 30.0
```

### Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `hostname` | string | `"localhost"` | Hostname/IP to bind to |
| `port` | integer | `5699` | Port to listen on (1-65535) |
| `cert_path` | string | None | Path to TLS certificate file |
| `key_path` | string | None | Path to TLS private key file |
| `timeout` | float | `30.0` | Request timeout in seconds |

### Notes

- If `cert_path` and `key_path` are omitted, a self-signed certificate is auto-generated
- Both `cert_path` and `key_path` must be provided together (or neither)
- Certificate files must exist and be readable

## Content Section

Content serving configuration.

```toml
[content]
document_root = "./public"
default_language = "en"
enable_directory_listing = false
```

### Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `document_root` | string | `"./public"` | Root directory for serving files |
| `default_language` | string | `"en"` | Default language for negotiation |
| `enable_directory_listing` | boolean | `false` | Allow directory index listings |

### Notes

- `document_root` can be absolute or relative to the config file
- The directory must exist and be readable
- `default_language` should be a valid BCP47 language tag

## Categories Section

UDC content category mappings.

```toml
[categories]
"/pattern/**" = 0-9
```

### Format

Each entry maps a glob pattern to a UDC category value (0-9):

| Value | Status Code | UDC Category |
|-------|-------------|--------------|
| 0 | 20 | Generalities |
| 1 | 21 | Philosophy |
| 2 | 22 | Religion |
| 3 | 23 | Social Sciences |
| 4 | 24 | (Reserved) |
| 5 | 25 | Natural Sciences |
| 6 | 26 | Technology |
| 7 | 27 | Arts |
| 8 | 28 | Literature |
| 9 | 29 | History |

### Pattern Syntax

| Pattern | Description |
|---------|-------------|
| `*` | Match any characters except `/` |
| `**` | Match any characters including `/` |
| `?` | Match single character |

### Examples

```toml
[categories]
"/science/**" = 5          # All under /science/
"/tech/*.scroll" = 6       # .scroll files in /tech/
"/arts/music/*" = 7        # Direct children of /arts/music/
"/**" = 0                  # Default for everything else
```

## ServerConfig Class

Python configuration class for programmatic use.

```python
from pathlib import Path
from amatl.server import ServerConfig

config = ServerConfig(
    # Network
    hostname="localhost",
    port=5699,

    # TLS
    cert_path=Path("/path/to/cert.pem"),
    key_path=Path("/path/to/key.pem"),

    # Content
    document_root=Path("./public"),
    default_language="en",
    enable_directory_listing=False,

    # Categories
    category_rules=[],

    # Behavior
    timeout=30.0,
    max_request_size=1024,
)
```

### Attributes

| Attribute | Type | Default | Description |
|-----------|------|---------|-------------|
| `hostname` | str | `"localhost"` | Bind hostname |
| `port` | int | `5699` | Listen port |
| `cert_path` | Path \| None | None | Certificate path |
| `key_path` | Path \| None | None | Key path |
| `document_root` | Path | `Path("./public")` | Document root |
| `default_language` | str | `"en"` | Default language |
| `enable_directory_listing` | bool | `False` | Allow listings |
| `category_rules` | list[CategoryRule] | `[]` | Category mappings |
| `timeout` | float | `30.0` | Request timeout |
| `max_request_size` | int | `1024` | Max request bytes |

### Methods

#### `from_toml(path: Path) -> ServerConfig`

Load configuration from a TOML file.

```python
config = ServerConfig.from_toml(Path("server.toml"))
```

#### `validate() -> None`

Validate configuration, raising `ValueError` if invalid.

```python
config.validate()
```

## CategoryRule Class

Define content category mappings.

```python
from amatl.server import CategoryRule

rule = CategoryRule(
    pattern="/science/**",
    category_value=5,
)
```

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `pattern` | str | Glob pattern to match |
| `category_value` | int | UDC category (0-9) |

## CLI Override Precedence

When using both config file and CLI options:

1. CLI options override config file values
2. Config file values override defaults
3. Defaults are used when nothing is specified

```bash
# Port 5699 from config, but override to 5700
amatl serve --config server.toml --port 5700
```

## Validation Rules

The server validates configuration on startup:

| Rule | Error |
|------|-------|
| Port must be 1-65535 | `Invalid port: {port}` |
| Timeout must be > 0 | `Invalid timeout: {timeout}` |
| max_request_size must be > 0 | `Invalid max_request_size` |
| Both cert and key or neither | `Both cert_path and key_path must be provided` |
| Certificate file must exist | `Certificate file not found` |
| Key file must exist | `Key file not found` |
| Document root must exist | `Document root not found` |
| Document root must be directory | `Document root is not a directory` |
