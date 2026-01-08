"""Tests for status code handling."""

import pytest

from amatl.protocol.status import (
    StatusCode,
    interpret_status,
    is_error,
    is_input,
    is_redirect,
    is_success,
)


class TestStatusCode:
    """Tests for StatusCode enum."""

    def test_input_status_codes(self) -> None:
        """Test input status codes are in correct range."""
        assert StatusCode.INPUT == 10
        assert StatusCode.SENSITIVE_INPUT == 11

    def test_success_status_codes(self) -> None:
        """Test success status codes use UDC classification."""
        assert StatusCode.SUCCESS_GENERAL == 20
        assert StatusCode.SUCCESS_PHILOSOPHY == 21
        assert StatusCode.SUCCESS_RELIGION == 22
        assert StatusCode.SUCCESS_SOCIAL == 23
        assert StatusCode.SUCCESS_DEFAULT == 24
        assert StatusCode.SUCCESS_MATH == 25
        assert StatusCode.SUCCESS_APPLIED == 26
        assert StatusCode.SUCCESS_ARTS == 27
        assert StatusCode.SUCCESS_LINGUISTICS == 28
        assert StatusCode.SUCCESS_GEOGRAPHY == 29

    def test_redirect_status_codes(self) -> None:
        """Test redirect status codes."""
        assert StatusCode.REDIRECT_TEMPORARY == 30
        assert StatusCode.REDIRECT_PERMANENT == 31

    def test_temporary_failure_codes(self) -> None:
        """Test temporary failure status codes."""
        assert StatusCode.TEMPORARY_FAILURE == 40
        assert StatusCode.SERVER_UNAVAILABLE == 41
        assert StatusCode.CGI_ERROR == 42
        assert StatusCode.PROXY_ERROR == 43
        assert StatusCode.SLOW_DOWN == 44

    def test_permanent_failure_codes(self) -> None:
        """Test permanent failure status codes."""
        assert StatusCode.PERMANENT_FAILURE == 50
        assert StatusCode.NOT_FOUND == 51
        assert StatusCode.GONE == 52
        assert StatusCode.PROXY_REQUEST_REFUSED == 53
        assert StatusCode.BAD_REQUEST == 59

    def test_certificate_status_codes(self) -> None:
        """Test client certificate status codes."""
        assert StatusCode.CLIENT_CERTIFICATE_REQUIRED == 60
        assert StatusCode.CERTIFICATE_NOT_AUTHORIZED == 61
        assert StatusCode.CERTIFICATE_NOT_VALID == 62


class TestStatusCodeProperties:
    """Tests for StatusCode properties."""

    @pytest.mark.parametrize(
        "status",
        [
            StatusCode.SUCCESS_GENERAL,
            StatusCode.SUCCESS_DEFAULT,
            StatusCode.SUCCESS_ARTS,
        ],
    )
    def test_is_success_property(self, status: StatusCode) -> None:
        """Test is_success property for success codes."""
        assert status.is_success is True
        assert status.is_error is False
        assert status.is_redirect is False

    @pytest.mark.parametrize(
        "status",
        [StatusCode.REDIRECT_TEMPORARY, StatusCode.REDIRECT_PERMANENT],
    )
    def test_is_redirect_property(self, status: StatusCode) -> None:
        """Test is_redirect property for redirect codes."""
        assert status.is_redirect is True
        assert status.is_success is False

    @pytest.mark.parametrize(
        "status",
        [
            StatusCode.TEMPORARY_FAILURE,
            StatusCode.NOT_FOUND,
            StatusCode.CLIENT_CERTIFICATE_REQUIRED,
        ],
    )
    def test_is_error_property(self, status: StatusCode) -> None:
        """Test is_error property for error codes."""
        assert status.is_error is True
        assert status.is_success is False

    def test_udc_category_for_success(self) -> None:
        """Test UDC category extraction for success codes."""
        assert StatusCode.SUCCESS_GENERAL.udc_category == 0
        assert StatusCode.SUCCESS_PHILOSOPHY.udc_category == 1
        assert StatusCode.SUCCESS_DEFAULT.udc_category == 4
        assert StatusCode.SUCCESS_GEOGRAPHY.udc_category == 9

    def test_udc_category_for_non_success(self) -> None:
        """Test UDC category returns None for non-success codes."""
        assert StatusCode.NOT_FOUND.udc_category is None
        assert StatusCode.REDIRECT_TEMPORARY.udc_category is None


class TestHelperFunctions:
    """Tests for module-level helper functions."""

    def test_is_success_function(self) -> None:
        """Test is_success function with various status codes."""
        assert is_success(20) is True
        assert is_success(24) is True
        assert is_success(29) is True
        assert is_success(19) is False
        assert is_success(30) is False
        assert is_success(51) is False

    def test_is_input_function(self) -> None:
        """Test is_input function with various status codes."""
        assert is_input(10) is True
        assert is_input(11) is True
        assert is_input(9) is False
        assert is_input(20) is False

    def test_is_redirect_function(self) -> None:
        """Test is_redirect function with various status codes."""
        assert is_redirect(30) is True
        assert is_redirect(31) is True
        assert is_redirect(29) is False
        assert is_redirect(40) is False

    def test_is_error_function(self) -> None:
        """Test is_error function with various status codes."""
        assert is_error(40) is True
        assert is_error(51) is True
        assert is_error(62) is True
        assert is_error(39) is False
        assert is_error(20) is False

    def test_interpret_status_success(self) -> None:
        """Test interpret_status for success codes includes UDC category."""
        assert interpret_status(20) == "SUCCESS (General)"
        assert interpret_status(24) == "SUCCESS (Default)"
        assert interpret_status(28) == "SUCCESS (Linguistics)"

    def test_interpret_status_other_categories(self) -> None:
        """Test interpret_status for non-success codes."""
        assert interpret_status(10) == "INPUT"
        assert interpret_status(30) == "REDIRECT"
        assert interpret_status(40) == "TEMPORARY FAILURE"
        assert interpret_status(51) == "PERMANENT FAILURE"
        assert interpret_status(60) == "CLIENT CERTIFICATE"

    def test_interpret_status_unknown(self) -> None:
        """Test interpret_status for unknown codes."""
        assert interpret_status(0) == "UNKNOWN"
        assert interpret_status(99) == "UNKNOWN"
