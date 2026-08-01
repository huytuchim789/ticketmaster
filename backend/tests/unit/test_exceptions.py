from application.exceptions import (
    AppError,
    ConflictError,
    NotFoundError,
    UnauthorizedError,
)


def test_app_error_defaults_to_500() -> None:
    exc = AppError("boom")
    assert exc.status_code == 500
    assert exc.message == "boom"


def test_conflict_error_is_409() -> None:
    assert ConflictError("conflict").status_code == 409


def test_unauthorized_error_is_401() -> None:
    assert UnauthorizedError("no access").status_code == 401


def test_not_found_error_is_404() -> None:
    assert NotFoundError("missing").status_code == 404


def test_hierarchy() -> None:
    assert issubclass(ConflictError, AppError)
    assert issubclass(UnauthorizedError, AppError)
    assert issubclass(NotFoundError, AppError)
