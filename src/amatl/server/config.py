"""Server configuration for Scroll protocol.

This module provides configuration dataclasses for the Scroll server,
including server settings, TLS paths, content options, and category rules.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .catalog import CategoryRule

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


@dataclass(frozen=True)
class RequestContext:
    """Context information for a request.

    Contains connection metadata not included in the request itself.

    Attributes:
        client_ip: Client's IP address.
        client_port: Client's port number.
        client_cert_fingerprint: SHA256 fingerprint of client cert, if provided.
        server_hostname: Server hostname from TLS SNI.
    """

    client_ip: str
    client_port: int
    client_cert_fingerprint: str | None = None
    server_hostname: str = ""


@dataclass
class ServerConfig:
    """Configuration for Scroll server.

    Attributes:
        hostname: Hostname to bind to.
        port: Port to listen on (default: 5699).
        cert_path: Path to TLS certificate file.
        key_path: Path to TLS private key file.
        document_root: Root directory for serving files.
        default_language: Default language for content negotiation.
        category_rules: List of path pattern to UDC category mappings.
        timeout: Request timeout in seconds.
        max_request_size: Maximum request line size in bytes.

    Examples:
        >>> config = ServerConfig(
        ...     hostname="example.com",
        ...     cert_path=Path("/etc/ssl/cert.pem"),
        ...     key_path=Path("/etc/ssl/key.pem"),
        ...     document_root=Path("/var/www"),
        ... )

        >>> config = ServerConfig.from_toml(Path("server.toml"))
    """

    # Network
    hostname: str = "localhost"
    port: int = 5699

    # TLS
    cert_path: Path | None = None
    key_path: Path | None = None

    # Content
    document_root: Path = field(default_factory=lambda: Path.cwd() / "public")
    default_language: str = "en"
    enable_directory_listing: bool = False

    # Content categorization
    category_rules: list[CategoryRule] = field(default_factory=list)

    # Server behavior
    timeout: float = 30.0
    max_request_size: int = 1024

    @classmethod
    def from_toml(cls, path: Path) -> ServerConfig:
        """Load configuration from TOML file.

        Args:
            path: Path to TOML configuration file.

        Returns:
            ServerConfig instance.

        Raises:
            FileNotFoundError: If config file doesn't exist.
            ValueError: If config is invalid.

        Examples:
            >>> config = ServerConfig.from_toml(Path("server.toml"))
        """
        # Import here to avoid circular dependency
        from .catalog import CategoryRule

        with open(path, "rb") as f:
            data = tomllib.load(f)

        # Parse server section
        server = data.get("server", {})
        hostname = server.get("hostname", "localhost")
        port = server.get("port", 5699)
        cert_path = Path(server["cert_path"]) if "cert_path" in server else None
        key_path = Path(server["key_path"]) if "key_path" in server else None
        timeout = server.get("timeout", 30.0)

        # Parse content section
        content = data.get("content", {})
        document_root = Path(content.get("document_root", "./public"))
        default_language = content.get("default_language", "en")
        enable_directory_listing = content.get("enable_directory_listing", False)

        # Parse category rules
        rules_data = data.get("categories", {})
        category_rules = []
        for pattern, category_value in rules_data.items():
            if isinstance(category_value, int):
                # Direct UDC number (0-9)
                category_rules.append(
                    CategoryRule(pattern=pattern, category_value=category_value)
                )

        return cls(
            hostname=hostname,
            port=port,
            cert_path=cert_path,
            key_path=key_path,
            document_root=document_root,
            default_language=default_language,
            enable_directory_listing=enable_directory_listing,
            category_rules=category_rules,
            timeout=timeout,
        )

    def validate(self) -> None:
        """Validate configuration.

        Raises:
            ValueError: If configuration is invalid.
        """
        if self.port < 1 or self.port > 65535:
            raise ValueError(f"Invalid port: {self.port}")

        if self.timeout <= 0:
            raise ValueError(f"Invalid timeout: {self.timeout}")

        if self.max_request_size <= 0:
            raise ValueError(f"Invalid max_request_size: {self.max_request_size}")

        # TLS requires both cert and key
        if (self.cert_path is None) != (self.key_path is None):
            raise ValueError("Both cert_path and key_path must be provided for TLS")

        if self.cert_path and not self.cert_path.exists():
            raise ValueError(f"Certificate file not found: {self.cert_path}")

        if self.key_path and not self.key_path.exists():
            raise ValueError(f"Key file not found: {self.key_path}")

        # Validate document root exists and is a directory
        if not self.document_root.exists():
            raise ValueError(f"Document root not found: {self.document_root}")

        if not self.document_root.is_dir():
            raise ValueError(f"Document root is not a directory: {self.document_root}")
