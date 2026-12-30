"""User login for the sample project."""

import hashlib
import hmac


def hash_password(password, salt):
    """Turn a password into a hash that is safe to store."""
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)


def login(users, username, password):
    """Return True if the username exists and the password is correct."""
    record = users.get(username)
    if record is None:
        return False
    salt, stored_hash = record
    return hmac.compare_digest(hash_password(password, salt), stored_hash)
