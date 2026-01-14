# Changelog

All notable changes to Amatl will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial release of Amatl
- Scroll protocol client with TOFU certificate verification
- Scroll protocol server with static file serving
- Language negotiation support (BCP47)
- UDC-based content categorization
- Scrolltext parser with HTML/Gemtext/plain text conversion
- CLI commands: `get`, `meta`, `serve`, `parse`, `validate`, `tofu`
- Auto-generated TLS certificates for servers
- TOFU database export/import functionality
- Comprehensive documentation

### Features

#### Client
- Async client API with context manager support
- Automatic redirect following with loop detection
- Metadata requests (document abstracts)
- Configurable timeout and redirect limits
- Exception hierarchy for error handling

#### Server
- Static file serving with language variants
- TOML configuration file support
- Content categorization via glob patterns
- Auto-generated self-signed certificates
- Configurable document root and defaults

#### Content
- Full scrolltext markup support
- 5 heading levels
- Nested lists (up to 4 levels)
- Ordered and unordered lists
- Link relations and sentiments
- Input links
- Inline formatting (bold, italic, code)
- Code blocks with language tags
- Format conversion (HTML, Gemtext, plain text)

#### CLI
- Rich terminal output with colors
- Verbose mode for debugging
- TOFU management commands
- Scrolltext validation and conversion

## [0.1.0] - 2024-XX-XX

Initial release.
