"""
utils/password_utils.py
------------------------
Password hashing helpers using only Python's standard library (hashlib).

We use PBKDF2-HMAC-SHA256 with a random salt per password (via
hashlib.pbkdf2_hmac). This is a standard, well-understood way to hash
passwords without needing any third-party crypto library:

    stored value = "<salt_hex>$<hash_hex>"

Plain-text passwords are NEVER stored in the database - only this
combined salt+hash string is stored in the *_password_hash columns.
"""

import hashlib
import os

_ITERATIONS = 100_000


def hash_password(plain_password: str) -> str:
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode("utf-8"), salt, _ITERATIONS
    )
    return f"{salt.hex()}${derived.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    try:
        salt_hex, hash_hex = stored_hash.split("$")
    except (ValueError, AttributeError):
        return False
    salt = bytes.fromhex(salt_hex)
    derived = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode("utf-8"), salt, _ITERATIONS
    )
    return derived.hex() == hash_hex
