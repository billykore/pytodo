"""scrypt implementation of the ``PasswordHasher`` port (standard library only)."""

import base64
import hashlib
import hmac
import os

_MAXMEM = 256 * 1024 * 1024
_SALT_BYTES = 16
_KEY_BYTES = 64


class ScryptPasswordHasher:
    """Hashes passwords with scrypt; the defaults are OWASP's minimum (n=2**17, r=8, p=1).

    Stored form: ``scrypt$n=<n>,r=<r>,p=<p>$<base64 salt>$<base64 key>``. Verification uses
    the parameters stored in the hash, so the cost can be raised without breaking accounts.
    """

    def __init__(self, n: int = 2**17, r: int = 8, p: int = 1) -> None:
        """Create the hasher.

        Args:
            n: CPU/memory cost (a power of two). Tests pass a small value.
            r: Block size.
            p: Parallelism.
        """
        self._n, self._r, self._p = n, r, p

    def hash(self, password: str) -> str:
        """Protect a password with a fresh random salt.

        Args:
            password: The password as typed.

        Returns:
            The self-describing hash string.
        """
        salt = os.urandom(_SALT_BYTES)
        key = _derive(password, salt, self._n, self._r, self._p)
        params = f"n={self._n},r={self._r},p={self._p}"
        return f"scrypt${params}${_b64(salt)}${_b64(key)}"

    def verify(self, password: str, password_hash: str) -> bool:
        """Check a password against a stored hash in constant time.

        Args:
            password: The password as typed.
            password_hash: A value returned by ``hash``.

        Returns:
            ``True`` if they match; ``False`` otherwise, including for malformed hashes.
        """
        try:
            scheme, params, salt_b64, key_b64 = password_hash.split("$")
            if scheme != "scrypt":
                return False
            values = dict(item.split("=") for item in params.split(","))
            n, r, p = int(values["n"]), int(values["r"]), int(values["p"])
            salt, expected = base64.b64decode(salt_b64), base64.b64decode(key_b64)
            actual = _derive(password, salt, n, r, p)
        except ValueError, KeyError:
            return False
        return hmac.compare_digest(actual, expected)


def _derive(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(
        password.encode(), salt=salt, n=n, r=r, p=p, maxmem=_MAXMEM, dklen=_KEY_BYTES
    )


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")
