from typing import Protocol


class SecurityService(Protocol):
    """Port for password hashing and JWT token creation/verification.

    Implemented by the concrete ``infrastructure.security`` adapter. Kept in
    the domain layer so ``application`` never imports ``infrastructure``.
    """

    def hash_password(self, password: str) -> str: ...

    def verify_password(self, password: str, password_hash: str) -> bool: ...

    def create_access_token(self, user_id: str) -> str: ...

    def decode_access_token(self, token: str) -> str | None: ...
