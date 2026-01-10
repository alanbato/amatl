"""Amatl CLI - Scroll protocol client and server.

This module provides a command-line interface for the Amatl Scroll client.
"""

from __future__ import annotations

import asyncio
import sys
from enum import Enum
from importlib.metadata import version as get_version
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

if TYPE_CHECKING:
    from tlacacoca import TOFUDatabase

import typer
from rich.console import Console
from rich.table import Table

from .client import (
    CertificateMismatchError,
    RedirectError,
    ScrollClient,
    ScrollClientError,
    ScrollConnectionError,
    ScrollProtocolError,
    ScrollTimeoutError,
    TLSError,
)
from .content import parse_scrolltext
from .protocol import (
    DEFAULT_PORT,
    REQUEST_TIMEOUT,
    ScrollResponse,
    StatusCode,
    interpret_status,
)
from .server import ServerConfig, run_server
from .utils import is_scroll_url

# Create console instances
console = Console()
error_console = Console(stderr=True, style="bold red")

# Main app
app = typer.Typer(
    name="amatl",
    help="Amatl - A modern Scroll protocol client and server",
    add_completion=True,
    no_args_is_help=True,
)


def _status_style(status: StatusCode) -> str:
    """Get Rich style for status code."""
    code = int(status)
    if 20 <= code < 30:
        return "bold green"
    elif 30 <= code < 40:
        return "bold yellow"
    elif 40 <= code < 50:
        return "bold orange1"
    else:
        return "bold red"


def _format_response(response: ScrollResponse, verbose: bool = False) -> None:
    """Format and print a Scroll response for display.

    Args:
        response: ScrollResponse object to format.
        verbose: Whether to show verbose output with headers.
    """
    if verbose:
        # Show full response details in a table
        table = Table(show_header=False, box=None, padding=(0, 1))
        table.add_column("Key", style="bold cyan", no_wrap=True)
        table.add_column("Value", style="white")

        status_style = _status_style(response.status)
        status_text = interpret_status(response.status)
        table.add_row(
            "Status",
            f"[{status_style}]{int(response.status)}[/] ({status_text})",
        )
        table.add_row("Meta", response.meta)

        if response.author:
            table.add_row("Author", response.author)
        if response.publish_date:
            table.add_row("Published", response.publish_date)
        if response.modification_date:
            table.add_row("Modified", response.modification_date)
        if response.mime_type:
            table.add_row("MIME Type", response.mime_type)

        console.print(table)
        console.print()  # Blank line before body

    if response.body:
        try:
            console.print(response.body.decode("utf-8"))
        except UnicodeDecodeError:
            console.print(f"[dim]<binary data, {len(response.body)} bytes>[/]")
    elif not response.is_success:
        # For non-success responses, show the meta as the message
        if not verbose:
            status_style = _status_style(response.status)
            console.print(
                f"[{status_style}][{int(response.status)}][/] {response.meta}"
            )


def _parse_languages(languages: str) -> list[str]:
    """Parse comma-separated language list."""
    return [lang.strip() for lang in languages.split(",") if lang.strip()]


# =============================================================================
# Client Commands
# =============================================================================


@app.command()
def get(
    url: Annotated[str, typer.Argument(help="Scroll URL to fetch")],
    languages: Annotated[
        str,
        typer.Option(
            "--languages",
            "-l",
            help="Comma-separated BCP47 language tags (e.g., en-US,fr)",
        ),
    ] = "en",
    max_redirects: Annotated[
        int,
        typer.Option("--max-redirects", "-r", help="Maximum redirects to follow"),
    ] = 5,
    no_redirects: Annotated[
        bool, typer.Option("--no-redirects", help="Do not follow redirects")
    ] = False,
    timeout: Annotated[
        float, typer.Option("--timeout", "-t", help="Request timeout in seconds")
    ] = REQUEST_TIMEOUT,
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="Show verbose output with headers"),
    ] = False,
    no_trust: Annotated[
        bool,
        typer.Option(
            "--no-trust", help="Disable auto-trust of certificates on first use"
        ),
    ] = False,
) -> None:
    """Fetch a resource from a Scroll server.

    Examples:

        # Get a URL
        $ amatl get scroll://example.net/page.scroll

        # Get with language preferences
        $ amatl get scroll://example.net/page.scroll --languages fr,en

        # Get with verbose output
        $ amatl get -v scroll://example.net/

        # Don't follow redirects
        $ amatl get --no-redirects scroll://example.net/
    """
    # Validate URL
    if not is_scroll_url(url):
        error_console.print(f"[red]Error:[/] Invalid Scroll URL: {url}")
        error_console.print("URL must start with scroll://")
        raise typer.Exit(code=1)

    async def _get() -> None:
        try:
            async with ScrollClient(
                languages=_parse_languages(languages),
                timeout=timeout,
                max_redirects=0 if no_redirects else max_redirects,
                auto_trust=not no_trust,
            ) as client:
                response = await client.get(url)
                _format_response(response, verbose=verbose)

                # Exit with non-zero status for errors
                if not response.is_success:
                    raise typer.Exit(code=1)

        except CertificateMismatchError as e:
            error_console.print("\n[bold red]Certificate Changed![/]")
            error_console.print(f"Host: {e.hostname}:{e.port}")
            expected = e.expected_fingerprint[:32]
            received = e.received_fingerprint[:32]
            error_console.print(f"Expected fingerprint: {expected}...")
            error_console.print(f"Received fingerprint: {received}...")
            error_console.print("\n[yellow]This could indicate:[/]")
            error_console.print("  1. A man-in-the-middle attack")
            error_console.print("  2. Legitimate certificate renewal")
            error_console.print("\n[cyan]To trust the new certificate, run:[/]")
            error_console.print(f"  amatl tofu trust {e.hostname} --port {e.port}")
            raise typer.Exit(code=1) from e
        except RedirectError as e:
            error_console.print(f"[red]Redirect error:[/] {e.reason}")
            error_console.print(f"URL: {e.url}")
            raise typer.Exit(code=1) from e
        except ScrollConnectionError as e:
            error_console.print(
                f"[red]Connection error:[/] Could not connect to {e.hostname}:{e.port}"
            )
            error_console.print(f"Cause: {e.cause}")
            raise typer.Exit(code=1) from e
        except ScrollTimeoutError as e:
            error_console.print(
                f"[red]Timeout:[/] Request timed out after {e.timeout}s"
            )
            raise typer.Exit(code=1) from e
        except TLSError as e:
            error_console.print(f"[red]TLS error:[/] {e.hostname}: {e.cause}")
            raise typer.Exit(code=1) from e
        except ScrollProtocolError as e:
            error_console.print(f"[red]Protocol error:[/] {e.message}")
            raise typer.Exit(code=1) from e
        except ScrollClientError as e:
            error_console.print(f"[red]Error:[/] {e}")
            raise typer.Exit(code=1) from e
        except ValueError as e:
            error_console.print(f"[red]Error:[/] {e}")
            raise typer.Exit(code=1) from e

    asyncio.run(_get())


@app.command()
def meta(
    url: Annotated[str, typer.Argument(help="Scroll URL to fetch metadata for")],
    languages: Annotated[
        str,
        typer.Option(
            "--languages",
            "-l",
            help="Comma-separated BCP47 language tags",
        ),
    ] = "en",
    timeout: Annotated[
        float, typer.Option("--timeout", "-t", help="Request timeout in seconds")
    ] = REQUEST_TIMEOUT,
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="Show verbose output with headers"),
    ] = False,
    no_trust: Annotated[
        bool,
        typer.Option(
            "--no-trust", help="Disable auto-trust of certificates on first use"
        ),
    ] = False,
) -> None:
    """Fetch resource metadata/abstract from a Scroll server.

    Makes a metadata request (prefixed with +) to get the abstract
    or summary of a resource without fetching the full content.

    Examples:

        # Get metadata for an article
        $ amatl meta scroll://example.net/article.scroll

        # Get metadata with verbose output
        $ amatl meta -v scroll://example.net/article.scroll
    """
    # Validate URL
    if not is_scroll_url(url):
        error_console.print(f"[red]Error:[/] Invalid Scroll URL: {url}")
        error_console.print("URL must start with scroll://")
        raise typer.Exit(code=1)

    async def _meta() -> None:
        try:
            async with ScrollClient(
                languages=_parse_languages(languages),
                timeout=timeout,
                auto_trust=not no_trust,
            ) as client:
                response = await client.get_metadata(url)
                # Always show metadata headers for meta command
                _format_response(response, verbose=True)

                if not response.is_success:
                    raise typer.Exit(code=1)

        except CertificateMismatchError as e:
            error_console.print("\n[bold red]Certificate Changed![/]")
            error_console.print(f"Host: {e.hostname}:{e.port}")
            error_console.print(
                f"Expected fingerprint: {e.expected_fingerprint[:32]}..."
            )
            error_console.print(
                f"Received fingerprint: {e.received_fingerprint[:32]}..."
            )
            error_console.print("\n[cyan]To trust the new certificate, run:[/]")
            error_console.print(f"  amatl tofu trust {e.hostname} --port {e.port}")
            raise typer.Exit(code=1) from e
        except ScrollClientError as e:
            error_console.print(f"[red]Error:[/] {e}")
            raise typer.Exit(code=1) from e
        except ValueError as e:
            error_console.print(f"[red]Error:[/] {e}")
            raise typer.Exit(code=1) from e

    asyncio.run(_meta())


# =============================================================================
# Server Command
# =============================================================================


@app.command()
def serve(
    document_root: Annotated[
        Path | None,
        typer.Argument(
            help="Document root directory (required if not using --config)",
            exists=True,
            file_okay=False,
            dir_okay=True,
            resolve_path=True,
        ),
    ] = None,
    config_file: Annotated[
        Path | None,
        typer.Option(
            "--config",
            "-c",
            help="Path to TOML configuration file",
            exists=True,
            file_okay=True,
            dir_okay=False,
            resolve_path=True,
        ),
    ] = None,
    hostname: Annotated[
        str | None,
        typer.Option("--host", "-h", help="Hostname to bind to"),
    ] = None,
    port: Annotated[
        int | None,
        typer.Option("--port", "-p", help="Port to listen on"),
    ] = None,
    cert: Annotated[
        Path | None,
        typer.Option(
            "--cert",
            help="Path to TLS certificate (auto-generated if omitted)",
            file_okay=True,
            dir_okay=False,
            resolve_path=True,
        ),
    ] = None,
    key: Annotated[
        Path | None,
        typer.Option(
            "--key",
            help="Path to TLS private key (auto-generated if omitted)",
            file_okay=True,
            dir_okay=False,
            resolve_path=True,
        ),
    ] = None,
    default_language: Annotated[
        str | None,
        typer.Option("--language", help="Default language for content negotiation"),
    ] = None,
) -> None:
    """Start a Scroll server to serve files from a directory.

    Either provide a document root directory as argument, or use --config
    to load settings from a TOML file. CLI options override config file values.

    If no TLS certificate is provided, a self-signed certificate will be
    automatically generated for the hostname (stored in ~/.amatl/certs/).

    Examples:

        # Serve with auto-generated certificate
        $ amatl serve ./public

        # Serve with custom certificate
        $ amatl serve ./public --cert cert.pem --key key.pem

        # Serve using config file
        $ amatl serve --config server.toml

        # Serve with config file and CLI overrides
        $ amatl serve --config server.toml --port 8080
    """

    def _generate_self_signed_cert(hostname: str) -> tuple[Path, Path]:
        """Generate a self-signed certificate for the hostname."""
        from tlacacoca import generate_self_signed_cert

        cert_dir = Path.home() / ".amatl" / "certs"
        cert_dir.mkdir(parents=True, exist_ok=True)

        cert_path = cert_dir / f"{hostname}.crt"
        key_path = cert_dir / f"{hostname}.key"

        # Generate if doesn't exist
        if not cert_path.exists() or not key_path.exists():
            console.print(
                f"[cyan]Generating self-signed certificate for {hostname}...[/]"
            )
            cert_pem, key_pem = generate_self_signed_cert(
                hostname=hostname,
                organization="Amatl Server",
                valid_days=365,
            )
            cert_path.write_bytes(cert_pem)
            key_path.write_bytes(key_pem)
            # Set restrictive permissions on key
            key_path.chmod(0o600)
            console.print(f"[green]Certificate saved to {cert_path}[/]")
        else:
            console.print(f"[dim]Using existing certificate: {cert_path}[/]")

        return cert_path, key_path

    async def _serve() -> None:
        try:
            # Load configuration
            if config_file:
                config = ServerConfig.from_toml(config_file)

                # CLI arguments override config file
                if hostname is not None:
                    config.hostname = hostname
                if port is not None:
                    config.port = port
                if document_root is not None:
                    config.document_root = document_root
                if cert is not None:
                    config.cert_path = cert
                if key is not None:
                    config.key_path = key
                if default_language is not None:
                    config.default_language = default_language
            else:
                # No config file - require document root
                if document_root is None:
                    error_console.print(
                        "[red]Error:[/] Document root is required "
                        "(either as argument or via --config)"
                    )
                    raise typer.Exit(code=1)

                # Create config from CLI arguments
                config = ServerConfig(
                    hostname=hostname or "localhost",
                    port=port or DEFAULT_PORT,
                    document_root=document_root,
                    cert_path=cert,
                    key_path=key,
                    default_language=default_language or "en",
                )

            # Auto-generate certificate if not provided
            if config.cert_path is None or config.key_path is None:
                gen_cert, gen_key = _generate_self_signed_cert(config.hostname)
                config.cert_path = gen_cert
                config.key_path = gen_key

            # Display startup info
            console.print("[bold cyan]Amatl Scroll Server[/]")
            console.print(f"[cyan]Document root:[/] {config.document_root}")
            console.print(f"[cyan]Listening on:[/] {config.hostname}:{config.port}")
            if config.cert_path:
                console.print(f"[cyan]TLS enabled:[/] {config.cert_path}")
            console.print()

            await run_server(config)

        except ValueError as e:
            error_console.print(f"[red]Configuration error:[/] {e}")
            raise typer.Exit(code=1) from e
        except OSError as e:
            error_console.print(f"[red]Server error:[/] {e}")
            raise typer.Exit(code=1) from e
        except KeyboardInterrupt:
            console.print("\n[bold blue]Server stopped.[/]")
            raise typer.Exit(code=0) from None

    asyncio.run(_serve())


# =============================================================================
# TOFU Commands
# =============================================================================

tofu_app = typer.Typer(
    help="Manage TOFU (Trust-On-First-Use) certificate database",
    no_args_is_help=True,
)
app.add_typer(tofu_app, name="tofu")


def _get_tofu_db() -> TOFUDatabase:
    """Get the TOFU database instance."""
    from tlacacoca import TOFUDatabase

    db_path = Path.home() / ".amatl" / "tofu.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return TOFUDatabase(db_path)


@tofu_app.command("list")
def tofu_list() -> None:
    """List all known hosts in TOFU database.

    Examples:

        $ amatl tofu list
    """
    db = _get_tofu_db()
    hosts = db.list_hosts()

    if not hosts:
        console.print("[yellow]No known hosts in TOFU database.[/]")
        return

    table = Table(title="Known Hosts (TOFU)")
    table.add_column("Hostname", style="cyan")
    table.add_column("Port", justify="right")
    table.add_column("Fingerprint", style="dim")
    table.add_column("First Seen")
    table.add_column("Last Seen")

    for host in hosts:
        table.add_row(
            host["hostname"],
            str(host["port"]),
            host["fingerprint"][:16] + "...",
            host["first_seen"][:10],
            host["last_seen"][:10],
        )

    console.print(table)


@tofu_app.command("trust")
def tofu_trust(
    hostname: Annotated[str, typer.Argument(help="Hostname to trust")],
    port: Annotated[
        int, typer.Option("--port", "-p", help="Port number")
    ] = DEFAULT_PORT,
) -> None:
    """Trust a certificate for a host by connecting and fetching it.

    This command connects to the host, retrieves its certificate,
    and adds it to (or updates it in) the TOFU database.

    Examples:

        # Trust a host on default port
        $ amatl tofu trust example.net

        # Trust a host on custom port
        $ amatl tofu trust example.net --port 5700
    """

    async def _trust() -> None:
        try:
            console.print(f"[cyan]Connecting to {hostname}:{port}...[/]")

            # Connect with auto-trust enabled
            async with ScrollClient(
                auto_trust=True,
                timeout=30.0,
            ) as client:
                url = f"scroll://{hostname}:{port}/"
                try:
                    await client.get(url)
                except ScrollClientError:
                    # We might get an error, but the certificate should still be trusted
                    pass

            console.print(f"[green]Certificate trusted for {hostname}:{port}[/]")

        except Exception as e:
            error_console.print(f"[red]Error:[/] {e}")
            raise typer.Exit(code=1) from e

    asyncio.run(_trust())


@tofu_app.command("revoke")
def tofu_revoke(
    hostname: Annotated[str, typer.Argument(help="Hostname to revoke")],
    port: Annotated[
        int | None,
        typer.Option("--port", "-p", help="Port number (omit to revoke all ports)"),
    ] = None,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Skip confirmation")
    ] = False,
) -> None:
    """Remove a host from the TOFU database.

    When --port is specified, revokes only that specific host:port entry.
    When --port is omitted, revokes ALL entries for the hostname.

    Examples:

        # Revoke a specific port
        $ amatl tofu revoke example.net --port 5699

        # Revoke all entries for a host
        $ amatl tofu revoke example.net --force
    """
    db = _get_tofu_db()

    if port is not None:
        # Specific port
        if db.revoke(hostname, port):
            console.print(f"[green]Revoked certificate for {hostname}:{port}[/]")
        else:
            console.print(f"[yellow]Host {hostname}:{port} not in database[/]")
    else:
        # All ports for hostname
        count = db.count_by_hostname(hostname)

        if count == 0:
            console.print(f"[yellow]Host {hostname} not in database[/]")
            return

        if not force:
            confirm = typer.confirm(f"Revoke all {count} entries for {hostname}?")
            if not confirm:
                raise typer.Abort()

        deleted = db.revoke_by_hostname(hostname)
        console.print(f"[green]Revoked {deleted} entries for {hostname}[/]")


@tofu_app.command("export")
def tofu_export(
    file: Annotated[Path, typer.Argument(help="Output TOML file path")],
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Overwrite existing file")
    ] = False,
) -> None:
    """Export TOFU database to a TOML file.

    Creates a human-readable backup of trusted hosts that can be
    edited, shared, or imported on another machine.

    Examples:

        $ amatl tofu export trusted.toml

        # Overwrite existing file
        $ amatl tofu export trusted.toml --force
    """
    if file.exists() and not force:
        error_console.print(
            f"[red]Error:[/] File {file} already exists. Use --force to overwrite."
        )
        raise typer.Exit(code=1)

    try:
        db = _get_tofu_db()
        count = db.export_toml(file)
        console.print(f"[green]Exported {count} hosts to {file}[/]")
    except Exception as e:
        error_console.print(f"[red]Error exporting database:[/] {e}")
        raise typer.Exit(code=1) from e


@tofu_app.command("import")
def tofu_import(
    file: Annotated[
        Path,
        typer.Argument(
            help="Input TOML file path",
            exists=True,
            file_okay=True,
            dir_okay=False,
        ),
    ],
    replace: Annotated[
        bool, typer.Option("--replace", help="Replace all existing entries")
    ] = False,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Skip confirmations")
    ] = False,
) -> None:
    """Import TOFU database from a TOML file.

    By default, entries are merged with existing database.
    Use --replace to clear the database first.

    Examples:

        $ amatl tofu import trusted.toml

        # Replace entire database
        $ amatl tofu import trusted.toml --replace
    """
    if replace and not force:
        confirm = typer.confirm(
            "Replace mode will clear all existing entries. Continue?"
        )
        if not confirm:
            raise typer.Abort()

    def conflict_handler(hostname: str, port: int, old_fp: str, new_fp: str) -> bool:
        if force:
            return True

        console.print(f"\n[bold yellow]Fingerprint conflict for {hostname}:{port}[/]")
        console.print(f"  Current: {old_fp[:32]}...")
        console.print(f"  New:     {new_fp[:32]}...")
        return typer.confirm("Accept new fingerprint?", default=False)

    try:
        db = _get_tofu_db()
        added, updated, skipped = db.import_toml(
            file, merge=not replace, on_conflict=conflict_handler
        )

        console.print("\n[bold green]Import complete![/]")
        table = Table(show_header=False, box=None)
        table.add_column("Metric", style="bold cyan")
        table.add_column("Count", justify="right")
        table.add_row("Added", str(added))
        table.add_row("Updated", str(updated))
        table.add_row("Skipped", str(skipped))
        console.print(table)

    except FileNotFoundError as e:
        error_console.print(f"[red]Error:[/] {e}")
        raise typer.Exit(code=1) from e
    except ValueError as e:
        error_console.print(f"[red]Invalid TOML file:[/] {e}")
        raise typer.Exit(code=1) from e
    except Exception as e:
        error_console.print(f"[red]Error importing database:[/] {e}")
        raise typer.Exit(code=1) from e


# =============================================================================
# Parse Commands
# =============================================================================


class OutputFormat(str, Enum):
    """Output format for parse command."""

    html = "html"
    gemtext = "gemtext"
    plain = "plain"


@app.command()
def parse(
    file: Annotated[
        Path,
        typer.Argument(
            help="Scrolltext file to parse (use - for stdin)",
        ),
    ],
    format: Annotated[
        OutputFormat,
        typer.Option("--format", "-f", help="Output format"),
    ] = OutputFormat.html,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Output file (default: stdout)"),
    ] = None,
) -> None:
    """Parse a scrolltext file and convert to another format.

    Examples:

        # Convert to HTML
        $ amatl parse document.scroll --format html

        # Convert to Gemtext
        $ amatl parse document.scroll --format gemtext -o output.gmi

        # Convert to plain text
        $ amatl parse document.scroll --format plain

        # Read from stdin
        $ echo "# Hello" | amatl parse - --format html
    """
    try:
        # Read input
        if str(file) == "-":
            content = sys.stdin.read()
        else:
            if not file.exists():
                error_console.print(f"[red]Error:[/] File not found: {file}")
                raise typer.Exit(code=1)
            content = file.read_text(encoding="utf-8")

        # Parse
        doc = parse_scrolltext(content)

        # Convert
        if format == OutputFormat.html:
            result = doc.to_html()
        elif format == OutputFormat.gemtext:
            result = doc.to_gemtext()
        else:
            result = doc.to_plain()

        # Output
        if output:
            output.write_text(result, encoding="utf-8")
            console.print(f"[green]Written to {output}[/]")
        else:
            console.print(result)

    except UnicodeDecodeError as e:
        error_console.print(f"[red]Error:[/] File is not valid UTF-8: {e}")
        raise typer.Exit(code=1) from e
    except Exception as e:
        error_console.print(f"[red]Error:[/] {e}")
        raise typer.Exit(code=1) from e


@app.command()
def validate(
    file: Annotated[
        Path,
        typer.Argument(
            help="Scrolltext file to validate",
            exists=True,
            file_okay=True,
            dir_okay=False,
        ),
    ],
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="Show detailed parse results"),
    ] = False,
) -> None:
    """Validate a scrolltext file for syntax errors.

    Examples:

        $ amatl validate document.scroll

        # Show detailed parse tree
        $ amatl validate document.scroll --verbose
    """
    try:
        content = file.read_text(encoding="utf-8")
        doc = parse_scrolltext(content)

        console.print(f"[green]Valid scrolltext:[/] {file}")

        if verbose:
            table = Table(title="Document Structure", show_header=True)
            table.add_column("Node Type", style="cyan")
            table.add_column("Count", justify="right")

            # Count node types
            from collections import Counter

            from .content import (
                CodeBlock,
                Heading,
                Link,
                ListItem,
                Paragraph,
                Quote,
                ThematicBreak,
            )

            counts: Counter[str] = Counter()
            for node in doc.nodes:
                if isinstance(node, Heading):
                    counts[f"Heading (H{node.level})"] += 1
                elif isinstance(node, Paragraph):
                    counts["Paragraph"] += 1
                elif isinstance(node, Link):
                    link_type = "Input Link" if node.is_input else "Link"
                    counts[link_type] += 1
                elif isinstance(node, CodeBlock):
                    counts["Code Block"] += 1
                elif isinstance(node, Quote):
                    counts["Quote"] += 1
                elif isinstance(node, ListItem):
                    counts["List Item"] += 1
                elif isinstance(node, ThematicBreak):
                    counts["Thematic Break"] += 1

            for node_type, count in sorted(counts.items()):
                table.add_row(node_type, str(count))

            table.add_row("[bold]Total[/]", f"[bold]{len(doc.nodes)}[/]")

            console.print(table)

            if doc.title:
                console.print(f"\n[cyan]Title:[/] {doc.title}")

    except UnicodeDecodeError as e:
        error_console.print("[red]Invalid:[/] File is not valid UTF-8")
        error_console.print(f"Details: {e}")
        raise typer.Exit(code=1) from e
    except Exception as e:
        error_console.print(f"[red]Invalid:[/] {e}")
        raise typer.Exit(code=1) from e


# =============================================================================
# Version Command
# =============================================================================


@app.command()
def version() -> None:
    """Show version information."""
    console.print("[bold cyan]Amatl[/] - Scroll Protocol Client & Server")
    try:
        ver = get_version("amatl")
    except Exception:
        ver = "0.1.0"
    console.print(f"[bold]Version:[/] {ver}")
    console.print("[bold]Protocol:[/] Scroll (scroll://)")


# =============================================================================
# Entry Point
# =============================================================================


def main() -> None:
    """Main entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
