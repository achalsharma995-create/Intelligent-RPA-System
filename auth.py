"""
auth.py
Password hashing helpers for the login system.

Uses hashlib's PBKDF2-HMAC-SHA256 (standard library only, no extra
dependencies like bcrypt needed) with a unique random salt per user.
"""

import hashlib
import os
import binascii

PBKDF2_ITERATIONS = 100_000


def hash_password(password, salt_hex=None):
    """
    Hash a plaintext password with PBKDF2-HMAC-SHA256.
    If salt_hex is not provided, a new random salt is generated
    (use this path when creating a new user).
    Returns (hash_hex, salt_hex).
    """
    if salt_hex is None:
        salt = os.urandom(16)
    else:
        salt = binascii.unhexlify(salt_hex)

    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return binascii.hexlify(hashed).decode(), binascii.hexlify(salt).decode()


def verify_password(password, stored_hash_hex, salt_hex):
    """Check a plaintext password against a stored hash + salt."""
    computed_hash, _ = hash_password(password, salt_hex)
    return computed_hash == stored_hash_hex


def is_valid_username(username):
    """Basic sanity rules for usernames."""
    return bool(username) and 3 <= len(username.strip()) <= 30


def is_valid_password(password):
    """Basic sanity rules for passwords (kept simple for a mini project)."""
    return bool(password) and len(password) >= 4
