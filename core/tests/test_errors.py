from __future__ import annotations

from symph.api.errors import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    SymphError,
    ValidationError,
)


class TestSymphErrorHierarchy:
    def test_base_error_defaults(self) -> None:
        err = SymphError()
        assert err.status_code == 500
        assert err.code == "internal_error"
        assert err.message == "An internal error occurred"

    def test_base_error_custom_message(self) -> None:
        err = SymphError(message="custom")
        assert err.message == "custom"

    def test_base_error_with_details(self) -> None:
        err = SymphError(details={"key": "value"})
        assert err.details == {"key": "value"}

    def test_to_dict_structure(self) -> None:
        err = NotFoundError()
        d = err.to_dict()
        assert "error" in d
        assert d["error"]["code"] == "not_found"
        assert d["error"]["message"] == "Resource not found"

    def test_not_found(self) -> None:
        err = NotFoundError()
        assert err.status_code == 404
        assert err.code == "not_found"

    def test_validation_error(self) -> None:
        err = ValidationError()
        assert err.status_code == 422
        assert err.code == "validation_error"

    def test_authentication_error(self) -> None:
        err = AuthenticationError()
        assert err.status_code == 401
        assert err.code == "authentication_error"

    def test_authorization_error(self) -> None:
        err = AuthorizationError()
        assert err.status_code == 403
        assert err.code == "authorization_error"

    def test_conflict_error(self) -> None:
        err = ConflictError()
        assert err.status_code == 409
        assert err.code == "conflict"

    def test_service_unavailable(self) -> None:
        err = ServiceUnavailableError()
        assert err.status_code == 503
        assert err.code == "service_unavailable"
