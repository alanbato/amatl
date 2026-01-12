"""Scroll protocol response representation.

Success response format (20-29):
  Status SP MIME-type CRLF
  Author CRLF
  PublishDate CRLF
  ModificationDate CRLF
  Body

Error/Input/Redirect response format:
  Status SP Description CRLF
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from .constants import CRLF
from .status import StatusCode

# ISO8601 pattern with required Z suffix (UTC)
_ISO8601_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")


def validate_iso8601_date(date_str: str) -> bool:
    """Validate ISO8601 date string with required Z suffix.

    Per Scroll spec: "All dates are in UTC and ISO8601 format... The 'Z'
    suffix is required in all dates."

    Args:
        date_str: Date string to validate.

    Returns:
        True if valid or empty, False otherwise.

    Examples:
        >>> validate_iso8601_date("2024-01-15T12:00:00Z")
        True
        >>> validate_iso8601_date("2024-01-15T12:00:00.123Z")
        True
        >>> validate_iso8601_date("2024-01-15T12:00:00")
        False
        >>> validate_iso8601_date("")
        True
    """
    # Empty dates are allowed (optional metadata)
    if not date_str:
        return True

    # Check pattern match
    if not _ISO8601_PATTERN.match(date_str):
        return False

    # Verify it's actually a valid date (not 2024-99-99 etc.)
    try:
        datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


@dataclass(frozen=True)
class ScrollResponse:
    """Represents a Scroll protocol response.

    For success responses (20-29): includes meta (MIME type), author,
    dates, and body. For other statuses: includes meta (description) only.

    Attributes:
        status: Scroll status code (StatusCode enum value).
        meta: MIME type (success) or description (input/redirect/error).
        author: Author name (success responses only).
        publish_date: ISO8601 UTC publish date (success only).
        modification_date: ISO8601 UTC modification date (success only).
        body: Response body bytes (success only).

    Examples:
        >>> resp = ScrollResponse.success(
        ...     StatusCode.SUCCESS_DEFAULT,
        ...     "text/scroll",
        ...     author="Alice",
        ...     body=b"# Hello"
        ... )
        >>> resp.is_success
        True
        >>> resp.mime_type
        'text/scroll'
    """

    status: StatusCode
    meta: str
    author: str = ""
    publish_date: str = ""
    modification_date: str = ""
    body: bytes = b""

    @classmethod
    def success(
        cls,
        status: StatusCode,
        mime_type: str,
        author: str = "",
        publish_date: str = "",
        modification_date: str = "",
        body: bytes = b"",
    ) -> ScrollResponse:
        """Create a success response (20-29).

        Args:
            status: Success status code (20-29).
            mime_type: MIME type of content.
            author: Author name.
            publish_date: ISO8601 UTC publish date.
            modification_date: ISO8601 UTC modification date.
            body: Response body.

        Returns:
            ScrollResponse instance.

        Raises:
            ValueError: If status is not a success code or dates are invalid.

        Examples:
            >>> resp = ScrollResponse.success(
            ...     StatusCode.SUCCESS_LINGUISTICS,
            ...     "text/scroll",
            ...     author="Bob",
            ...     body=b"# Blog Post"
            ... )
            >>> resp.status
            <StatusCode.SUCCESS_LINGUISTICS: 28>
        """
        if not (20 <= status < 30):
            raise ValueError(f"Invalid success status: {status}")

        # Validate dates if provided (per spec: must be ISO8601 with Z suffix)
        if publish_date and not validate_iso8601_date(publish_date):
            raise ValueError(
                f"Invalid publish_date: must be ISO8601 UTC format with Z suffix, "
                f"got '{publish_date}'"
            )
        if modification_date and not validate_iso8601_date(modification_date):
            raise ValueError(
                f"Invalid modification_date: must be ISO8601 UTC format with Z suffix, "
                f"got '{modification_date}'"
            )

        return cls(
            status=status,
            meta=mime_type,
            author=author,
            publish_date=publish_date,
            modification_date=modification_date,
            body=body,
        )

    @classmethod
    def redirect(cls, url: str, permanent: bool = False) -> ScrollResponse:
        """Create a redirect response.

        Args:
            url: Redirect target URL.
            permanent: True for 31 (permanent), False for 30 (temporary).

        Returns:
            ScrollResponse instance.

        Examples:
            >>> resp = ScrollResponse.redirect("scroll://example.com/new")
            >>> resp.status
            <StatusCode.REDIRECT_TEMPORARY: 30>

            >>> resp = ScrollResponse.redirect(
            ...     "scroll://example.com/new", permanent=True
            ... )
            >>> resp.status
            <StatusCode.REDIRECT_PERMANENT: 31>
        """
        if permanent:
            status = StatusCode.REDIRECT_PERMANENT
        else:
            status = StatusCode.REDIRECT_TEMPORARY
        return cls(status=status, meta=url)

    @classmethod
    def error(cls, status: StatusCode, message: str) -> ScrollResponse:
        """Create an error response (40-69).

        Args:
            status: Error status code.
            message: Error description.

        Returns:
            ScrollResponse instance.

        Raises:
            ValueError: If status is not an error code.

        Examples:
            >>> resp = ScrollResponse.error(StatusCode.NOT_FOUND, "Page not found")
            >>> resp.status
            <StatusCode.NOT_FOUND: 51>
        """
        if not (40 <= status < 70):
            raise ValueError(f"Invalid error status: {status}")

        return cls(status=status, meta=message)

    @classmethod
    def not_found(cls, message: str = "Not found") -> ScrollResponse:
        """Create a 51 Not Found response.

        Args:
            message: Error message.

        Returns:
            ScrollResponse with NOT_FOUND status.
        """
        return cls(status=StatusCode.NOT_FOUND, meta=message)

    @classmethod
    def bad_request(cls, message: str = "Bad request") -> ScrollResponse:
        """Create a 59 Bad Request response.

        Args:
            message: Error message.

        Returns:
            ScrollResponse with BAD_REQUEST status.
        """
        return cls(status=StatusCode.BAD_REQUEST, meta=message)

    @classmethod
    def input_required(cls, prompt: str, sensitive: bool = False) -> ScrollResponse:
        """Create an input request response.

        Args:
            prompt: Input prompt for user.
            sensitive: True for sensitive input (11), False for normal (10).

        Returns:
            ScrollResponse instance.

        Examples:
            >>> resp = ScrollResponse.input_required("Enter your name:")
            >>> resp.status
            <StatusCode.INPUT: 10>

            >>> resp = ScrollResponse.input_required("Password:", sensitive=True)
            >>> resp.status
            <StatusCode.SENSITIVE_INPUT: 11>
        """
        status = StatusCode.SENSITIVE_INPUT if sensitive else StatusCode.INPUT
        return cls(status=status, meta=prompt)

    @property
    def is_success(self) -> bool:
        """Check if this is a success response (20-29)."""
        return 20 <= self.status < 30

    @property
    def is_redirect(self) -> bool:
        """Check if this is a redirect (30-39)."""
        return 30 <= self.status < 40

    @property
    def is_error(self) -> bool:
        """Check if this is an error (40-69)."""
        return 40 <= self.status < 70

    @property
    def is_input(self) -> bool:
        """Check if this requires input (10-19)."""
        return 10 <= self.status < 20

    @property
    def mime_type(self) -> str | None:
        """Get MIME type for success responses.

        Returns:
            MIME type string (without parameters) or None if not success.

        Examples:
            >>> resp = ScrollResponse.success(
            ...     StatusCode.SUCCESS_DEFAULT,
            ...     "text/scroll; charset=utf-8",
            ...     body=b"test"
            ... )
            >>> resp.mime_type
            'text/scroll'
        """
        if self.is_success:
            return self.meta.split(";")[0].strip()
        return None

    @property
    def charset(self) -> str:
        """Extract charset from MIME type, defaulting to utf-8.

        Returns:
            Charset name (defaults to 'utf-8').

        Examples:
            >>> resp = ScrollResponse.success(
            ...     StatusCode.SUCCESS_DEFAULT,
            ...     "text/scroll; charset=iso-8859-1",
            ...     body=b"test"
            ... )
            >>> resp.charset
            'iso-8859-1'
        """
        if not self.is_success:
            return "utf-8"

        # Look for charset parameter in meta
        parts = self.meta.split(";")
        for part in parts[1:]:
            key_value = part.strip().split("=", 1)
            if len(key_value) == 2:
                key, value = key_value
                if key.strip().lower() == "charset":
                    return value.strip()

        return "utf-8"

    @property
    def redirect_url(self) -> str | None:
        """Get redirect URL for redirect responses.

        Returns:
            Redirect URL or None if not a redirect.
        """
        if self.is_redirect:
            return self.meta
        return None

    @property
    def language(self) -> str | None:
        """Extract language from MIME type parameters.

        Returns:
            Language tag if specified in MIME type, None otherwise.
        """
        if not self.is_success:
            return None

        parts = self.meta.split(";")
        for part in parts[1:]:
            key_value = part.strip().split("=", 1)
            if len(key_value) == 2:
                key, value = key_value
                if key.strip().lower() == "lang":
                    return value.strip()

        return None

    def to_bytes(self) -> bytes:
        """Serialize response to bytes for transmission.

        Returns:
            Properly formatted response bytes.

        Examples:
            >>> resp = ScrollResponse.success(
            ...     StatusCode.SUCCESS_DEFAULT,
            ...     "text/scroll",
            ...     author="Alice",
            ...     publish_date="2024-01-01T00:00:00Z",
            ...     modification_date="2024-01-15T12:00:00Z",
            ...     body=b"# Hello"
            ... )
            >>> resp.to_bytes()[:30]
            b'24 text/scroll\\r\\nAlice\\r\\n2024'
        """
        if self.is_success:
            # Success format: status meta CRLF author CRLF pub CRLF mod CRLF body
            header = (
                f"{self.status.value} {self.meta}\r\n"
                f"{self.author}\r\n"
                f"{self.publish_date}\r\n"
                f"{self.modification_date}\r\n"
            ).encode()
            return header + self.body
        else:
            # Other format: status meta CRLF
            return f"{self.status.value} {self.meta}\r\n".encode()

    @classmethod
    def from_bytes(cls, data: bytes) -> ScrollResponse:
        """Parse a response from bytes.

        Args:
            data: Response bytes to parse.

        Returns:
            Parsed ScrollResponse instance.

        Raises:
            ValueError: If response is malformed.
        """
        # Find the first line
        crlf_pos = data.find(CRLF)
        if crlf_pos == -1:
            raise ValueError("Invalid response: missing CRLF")

        first_line = data[:crlf_pos].decode("utf-8")

        # Parse status and meta
        parts = first_line.split(" ", 1)
        if len(parts) != 2:
            raise ValueError("Invalid response header format")

        try:
            status = StatusCode(int(parts[0]))
        except ValueError as e:
            raise ValueError(f"Invalid status code: {parts[0]}") from e

        meta = parts[1]

        # For success responses, parse additional headers
        if 20 <= status < 30:
            remaining = data[crlf_pos + 2 :]
            lines = []
            pos = 0

            # Read author, publish_date, modification_date
            for _ in range(3):
                next_crlf = remaining.find(CRLF, pos)
                if next_crlf == -1:
                    raise ValueError("Invalid success response: missing header lines")
                lines.append(remaining[pos:next_crlf].decode("utf-8"))
                pos = next_crlf + 2

            author, publish_date, modification_date = lines
            body = remaining[pos:]

            return cls(
                status=status,
                meta=meta,
                author=author,
                publish_date=publish_date,
                modification_date=modification_date,
                body=body,
            )
        else:
            return cls(status=status, meta=meta)

    def __str__(self) -> str:
        """Return human-readable representation."""
        lines = [f"Status: {self.status.value} - {self.meta}"]
        if self.is_success:
            if self.author:
                lines.append(f"Author: {self.author}")
            if self.publish_date:
                lines.append(f"Published: {self.publish_date}")
            if self.body:
                lines.append(f"Body: {len(self.body)} bytes")
        return "\n".join(lines)
