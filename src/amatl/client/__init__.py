"""Scroll protocol client implementation.

This module provides a high-level async client for making Scroll protocol
requests with TOFU certificate verification, redirect following, and
language negotiation.

Examples:
    Basic GET request:

    >>> async with ScrollClient(languages=["en-US", "en"]) as client:
    ...     response = await client.get("scroll://example.com/page")
    ...     if response.is_success:
    ...         print(response.body.decode())

    Metadata request:

    >>> response = await client.get_metadata("scroll://example.com/article")
    >>> print(f"Author: {response.author}")

    Handle certificate changes:

    >>> from amatl.client import CertificateMismatchError
    >>> try:
    ...     response = await client.get("scroll://example.com/")
    ... except CertificateMismatchError as e:
    ...     print(f"Certificate changed for {e.hostname}!")
"""

from .client import ScrollClient
from .exceptions import (
    CertificateMismatchError,
    RedirectError,
    ScrollClientError,
    ScrollConnectionError,
    ScrollProtocolError,
    ScrollTimeoutError,
    TLSError,
)
from .protocol import ScrollClientProtocol

__all__ = [
    # Client
    "ScrollClient",
    "ScrollClientProtocol",
    # Exceptions
    "ScrollClientError",
    "ScrollConnectionError",
    "ScrollTimeoutError",
    "TLSError",
    "CertificateMismatchError",
    "RedirectError",
    "ScrollProtocolError",
]
