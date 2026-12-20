"""Passwords (scrypt, stdlib) and signed session tokens (JWT, HS256). Tokens carry only the user id;
role and tenant are read from the database on every request, so a role change or a deleted user takes effect immediately."""
from __future__ import annotations
import hashlib, hmac, os
from datetime import datetime, timedelta, timezone
import jwt

N, R, P = 2 ** 14, 8, 1


def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    return f"scrypt${salt.hex()}${hashlib.scrypt(pw.encode(), salt=salt, n=N, r=R, p=P, dklen=32).hex()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=N, r=R, p=P, dklen=32)
        return hmac.compare_digest(got, bytes.fromhex(digest))
    except Exception:
        return False


DUMMY_HASH = hash_password("not-a-real-password")   # compared when the email is unknown, so timing does not reveal who exists


def make_token(user_id: int, secret: str, ttl_minutes: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)
    return jwt.encode({"sub": str(user_id), "exp": exp}, secret, algorithm="HS256")


def read_token(token: str, secret: str) -> int | None:
    try:
        return int(jwt.decode(token, secret, algorithms=["HS256"])["sub"])    # algorithm pinned: rejects alg=none
    except Exception:
        return None
