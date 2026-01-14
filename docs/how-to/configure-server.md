# Configure Server

This guide covers all the ways to configure an Amatl server.

## Configuration Methods

Amatl servers can be configured via:

1. **CLI arguments** - Quick setup for simple cases
2. **TOML file** - Comprehensive configuration for production
3. **Python code** - Full programmatic control

CLI arguments override TOML file settings, allowing you to use a base config with runtime overrides.

## CLI Configuration

The simplest way to configure a server:

```bash
# Basic - uses defaults
amatl serve ./public

# Custom host and port
amatl serve ./public --host example.com --port 5700

# With TLS certificate
amatl serve ./public --cert cert.pem --key key.pem

# Set default language
amatl serve ./public --language en
```

## TOML Configuration

For production deployments, use a TOML configuration file.

### Basic Configuration

Create `server.toml`:

```toml
[server]
hostname = "example.com"
port = 5699

[content]
document_root = "/var/www/scroll"
default_language = "en"
```

Run with:

```bash
amatl serve --config server.toml
```

### Complete Configuration

```toml
[server]
# Network settings
hostname = "example.com"
port = 5699

# TLS certificates (auto-generated if omitted)
cert_path = "/etc/ssl/scroll/cert.pem"
key_path = "/etc/ssl/scroll/key.pem"

# Server behavior
timeout = 30.0  # Request timeout in seconds

[content]
# Content serving
document_root = "/var/www/scroll"
default_language = "en"
enable_directory_listing = false

# UDC content categories
[categories]
"/science/**" = 5
"/literature/**" = 8
"/history/**" = 9
"/technology/**" = 6
```

### Override with CLI

You can use a config file as a base and override specific settings:

```bash
# Use config but different port
amatl serve --config server.toml --port 5700

# Use config but different document root
amatl serve --config server.toml ./different-root
```

## Python Configuration

For full control, configure the server in Python.

### Using ServerConfig

```python
from pathlib import Path
from amatl.server import ServerConfig, ScrollServer

config = ServerConfig(
    # Network
    hostname="localhost",
    port=5699,

    # TLS (None = auto-generate)
    cert_path=Path("/etc/ssl/cert.pem"),
    key_path=Path("/etc/ssl/key.pem"),

    # Content
    document_root=Path("./public"),
    default_language="en",
    enable_directory_listing=False,

    # Behavior
    timeout=30.0,
    max_request_size=1024,
)

server = ScrollServer(config)
```

### Loading from TOML

```python
from pathlib import Path
from amatl.server import ServerConfig, ScrollServer

# Load from file
config = ServerConfig.from_toml(Path("server.toml"))

# Override specific settings
config.port = 5700
config.timeout = 60.0

server = ScrollServer(config)
```

### Adding Category Rules

```python
from amatl.server import ServerConfig, CategoryRule

config = ServerConfig(
    hostname="localhost",
    document_root=Path("./public"),
    category_rules=[
        CategoryRule(pattern="/science/**", category_value=5),
        CategoryRule(pattern="/arts/**", category_value=7),
    ],
)
```

## Configuration Reference

### Server Section

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `hostname` | string | `"localhost"` | Hostname to bind to |
| `port` | int | `5699` | Port to listen on |
| `cert_path` | path | None | TLS certificate file |
| `key_path` | path | None | TLS private key file |
| `timeout` | float | `30.0` | Request timeout (seconds) |

### Content Section

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `document_root` | path | `"./public"` | Root directory for files |
| `default_language` | string | `"en"` | Default language code |
| `enable_directory_listing` | bool | `false` | Allow directory listings |

### Categories Section

Map glob patterns to UDC category numbers (0-9):

```toml
[categories]
"/path/pattern/**" = <0-9>
```

## Auto-Generated Certificates

If no certificate is specified, Amatl automatically generates a self-signed certificate:

- Stored in `~/.amatl/certs/<hostname>.crt` and `~/.amatl/certs/<hostname>.key`
- Valid for 365 days
- Regenerated if missing

This is convenient for development but should be replaced with proper certificates in production.

## Validation

ServerConfig validates settings when the server starts:

- Port must be 1-65535
- Timeout must be positive
- Both cert_path and key_path must be provided together (or neither)
- Certificate and key files must exist if specified
- Document root must exist and be a directory

```python
config = ServerConfig(...)
config.validate()  # Raises ValueError if invalid
```

## See Also

- [Language Negotiation](language-negotiation.md) - Serve multilingual content
- [Content Categories](content-categories.md) - UDC classification
- [Configuration Reference](../reference/configuration.md) - Complete options list
