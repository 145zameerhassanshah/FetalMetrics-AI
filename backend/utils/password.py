import hashlib
import hmac
import secrets

from backend.config.security import security_config


def derive_key(password: str, salt: bytes) -> bytes:

    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=32768,
        r=8,
        p=3,
        maxmem=128 * 1024 * 1024,
        dklen=32,
    )


def hash_password(password: str) -> str:

    if not (
        security_config.PASSWORD_MIN_LENGTH
        <= len(password)
        <= security_config.PASSWORD_MAX_LENGTH
    ):
        raise ValueError(
            f"Password must contain {security_config.PASSWORD_MIN_LENGTH} to {security_config.PASSWORD_MAX_LENGTH} characters."
        )

    salt = secrets.token_bytes(16)

    result = derive_key(password, salt)

    return (
        f"scrypt:32768:8:3:"
        f"{salt.hex()}:{result.hex()}"
    )


def verify_password(
    password: str,
    stored_hash: str,
) -> bool:

    try:

        algorithm, n, r, p, salt, expected = (
            stored_hash.split(":")
        )

        if (algorithm, n, r, p) != (
            "scrypt", "32768", "8", "3"
        ):
            return False

        result = derive_key(
            password,
            bytes.fromhex(salt),
        )

        return hmac.compare_digest(
            result.hex(),
            expected,
        )

    except (ValueError, TypeError):
        return False