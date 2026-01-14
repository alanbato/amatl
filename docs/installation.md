# Installation

This guide covers installing Amatl for various use cases.

## Requirements

- **Python 3.10** or higher
- **TLS support** (included in standard Python)

## Quick Install

### Using uv (Recommended)

[uv](https://docs.astral.sh/uv/) is a fast Python package manager that makes installation simple:

```bash
# Install as a CLI tool
uv tool install amatl

# Or add to your project
uv add amatl
```

### Using pip

```bash
pip install amatl
```

### From Source

For development or to get the latest changes:

```bash
git clone https://github.com/alanbato/amatl.git
cd amatl
uv sync
```

## Verify Installation

After installation, verify everything works:

```bash
# Check version
amatl version

# Show help
amatl --help
```

You should see output like:

```
Amatl - Scroll Protocol Client & Server
Version: 0.1.0
Protocol: Scroll (scroll://)
```

## Development Installation

If you want to contribute or modify Amatl:

```bash
# Clone the repository
git clone https://github.com/alanbato/amatl.git
cd amatl

# Install with development dependencies
uv sync --group dev

# Run tests
pytest

# Run linter
ruff check src tests
```

## Building Documentation

To build the documentation locally:

```bash
# Install docs dependencies
uv sync --group docs

# Serve documentation with hot reload
mkdocs serve

# Build static site
mkdocs build
```

## Next Steps

Now that Amatl is installed:

- Follow the [Quick Start Guide](quickstart.md) to create your first server
- Learn about [CLI commands](reference/cli.md)
- Explore the [tutorials](tutorials/index.md)
