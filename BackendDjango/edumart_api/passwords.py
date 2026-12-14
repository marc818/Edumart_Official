
"""Password verification for legacy bcryptjs hashes and Django hashes."""

import bcrypt
from django.contrib.auth.hashers import check_password, make_password


def verify_password(raw_password: str, stored_hash: str | None) -> bool:
    if not stored_hash:
        return False

    if stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(
                raw_password.encode("utf-8"),
                stored_hash.encode("ascii"),
            )
        except (ValueError, TypeError):
            return False

    return check_password(raw_password, stored_hash)


def hash_new_password(raw_password: str) -> str:
    return make_password(raw_password)
