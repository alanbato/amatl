# CLI Reference

Complete reference for all Amatl command-line commands.

## Global Options

```bash
amatl [OPTIONS] COMMAND [ARGS]...
```

| Option | Description |
|--------|-------------|
| `--help` | Show help message |

## Commands

### `amatl get`

Fetch a resource from a Scroll server.

```bash
amatl get [OPTIONS] URL
```

**Arguments:**

| Argument | Required | Description |
|----------|----------|-------------|
| `URL` | Yes | Scroll URL to fetch (e.g., `scroll://example.net/`) |

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--languages` | `-l` | `en` | Comma-separated BCP47 language tags |
| `--max-redirects` | `-r` | `5` | Maximum redirects to follow |
| `--no-redirects` | | `false` | Do not follow redirects |
| `--timeout` | `-t` | `30` | Request timeout in seconds |
| `--verbose` | `-v` | `false` | Show response headers |
| `--no-trust` | | `false` | Disable auto-trust of certificates |

**Examples:**

```bash
# Basic request
amatl get scroll://example.net/

# With language preferences
amatl get scroll://example.net/ -l fr,en

# Verbose output with headers
amatl get -v scroll://example.net/

# Custom timeout
amatl get -t 60 scroll://example.net/

# Don't follow redirects
amatl get --no-redirects scroll://example.net/redirect
```

---

### `amatl meta`

Fetch resource metadata/abstract without full content.

```bash
amatl meta [OPTIONS] URL
```

**Arguments:**

| Argument | Required | Description |
|----------|----------|-------------|
| `URL` | Yes | Scroll URL to fetch metadata for |

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--languages` | `-l` | `en` | Comma-separated BCP47 language tags |
| `--timeout` | `-t` | `30` | Request timeout in seconds |
| `--verbose` | `-v` | `false` | Show verbose output |
| `--no-trust` | | `false` | Disable auto-trust of certificates |

**Examples:**

```bash
# Get metadata
amatl meta scroll://example.net/article.scroll

# With verbose output
amatl meta -v scroll://example.net/article.scroll
```

---

### `amatl serve`

Start a Scroll server to serve files.

```bash
amatl serve [OPTIONS] [DOCUMENT_ROOT]
```

**Arguments:**

| Argument | Required | Description |
|----------|----------|-------------|
| `DOCUMENT_ROOT` | No* | Directory to serve files from |

*Required if not using `--config`

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--config` | `-c` | | Path to TOML configuration file |
| `--host` | `-h` | `localhost` | Hostname to bind to |
| `--port` | `-p` | `5699` | Port to listen on |
| `--cert` | | | Path to TLS certificate |
| `--key` | | | Path to TLS private key |
| `--language` | | `en` | Default language for negotiation |

**Examples:**

```bash
# Serve current directory
amatl serve ./public

# Custom host and port
amatl serve ./public -h example.com -p 5700

# With TLS certificate
amatl serve ./public --cert cert.pem --key key.pem

# Using config file
amatl serve --config server.toml

# Config with overrides
amatl serve --config server.toml -p 5700
```

---

### `amatl parse`

Parse a scrolltext file and convert to another format.

```bash
amatl parse [OPTIONS] FILE
```

**Arguments:**

| Argument | Required | Description |
|----------|----------|-------------|
| `FILE` | Yes | Scrolltext file to parse (use `-` for stdin) |

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--format` | `-f` | `html` | Output format: `html`, `gemtext`, `plain` |
| `--output` | `-o` | stdout | Output file path |

**Examples:**

```bash
# Convert to HTML
amatl parse document.scroll

# Convert to Gemtext
amatl parse document.scroll -f gemtext

# Convert to plain text and save
amatl parse document.scroll -f plain -o output.txt

# Read from stdin
echo "# Hello" | amatl parse - -f html
```

---

### `amatl validate`

Validate a scrolltext file for syntax errors.

```bash
amatl validate [OPTIONS] FILE
```

**Arguments:**

| Argument | Required | Description |
|----------|----------|-------------|
| `FILE` | Yes | Scrolltext file to validate |

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--verbose` | `-v` | `false` | Show detailed parse results |

**Examples:**

```bash
# Basic validation
amatl validate document.scroll

# With document structure
amatl validate -v document.scroll
```

---

### `amatl tofu`

Manage TOFU (Trust-On-First-Use) certificate database.

```bash
amatl tofu COMMAND [ARGS]...
```

#### `amatl tofu list`

List all trusted hosts.

```bash
amatl tofu list
```

#### `amatl tofu trust`

Trust a certificate by connecting to the host.

```bash
amatl tofu trust [OPTIONS] HOSTNAME
```

**Arguments:**

| Argument | Required | Description |
|----------|----------|-------------|
| `HOSTNAME` | Yes | Hostname to trust |

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--port` | `-p` | `5699` | Port number |

**Examples:**

```bash
amatl tofu trust example.net
amatl tofu trust example.net -p 5700
```

#### `amatl tofu revoke`

Remove a host from the trust database.

```bash
amatl tofu revoke [OPTIONS] HOSTNAME
```

**Arguments:**

| Argument | Required | Description |
|----------|----------|-------------|
| `HOSTNAME` | Yes | Hostname to revoke |

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--port` | `-p` | | Port number (omit to revoke all) |
| `--force` | `-f` | `false` | Skip confirmation |

**Examples:**

```bash
# Revoke specific port
amatl tofu revoke example.net -p 5699

# Revoke all entries
amatl tofu revoke example.net -f
```

#### `amatl tofu export`

Export trust database to TOML file.

```bash
amatl tofu export [OPTIONS] FILE
```

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--force` | `-f` | `false` | Overwrite existing file |

#### `amatl tofu import`

Import trust database from TOML file.

```bash
amatl tofu import [OPTIONS] FILE
```

**Options:**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--replace` | | `false` | Replace all existing entries |
| `--force` | `-f` | `false` | Skip confirmations |

---

### `amatl version`

Show version information.

```bash
amatl version
```

**Output:**

```
Amatl - Scroll Protocol Client & Server
Version: 0.1.0
Protocol: Scroll (scroll://)
```

## Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | Error (invalid input, connection failed, etc.) |

## Environment Variables

Amatl does not currently use environment variables for configuration. Use CLI options or configuration files instead.

## File Locations

| File | Location | Description |
|------|----------|-------------|
| TOFU database | `~/.amatl/tofu.db` | Certificate trust database |
| Auto certificates | `~/.amatl/certs/` | Auto-generated TLS certificates |
