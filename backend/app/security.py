import os
import hashlib
import hmac
import base64
import ctypes
import ctypes.util

SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_LENGTH = 32

ARGON2_T_COST = 3
ARGON2_M_COST = 65536
ARGON2_PARALLELISM = 1
ARGON2_HASH_LEN = 32
ARGON2_SALT_LEN = 16
ARGON2_ENCODED_LEN = 256
ARGON2_OK = 0

_lib_name = ctypes.util.find_library("argon2")
_argon2 = ctypes.CDLL(_lib_name) if _lib_name else None

if _argon2 is not None:
    _argon2.argon2id_hash_encoded.argtypes = [
        ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
        ctypes.c_char_p, ctypes.c_size_t,
        ctypes.c_char_p, ctypes.c_size_t,
        ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t,
    ]
    _argon2.argon2id_hash_encoded.restype = ctypes.c_int
    _argon2.argon2id_verify.argtypes = [
        ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t,
    ]
    _argon2.argon2id_verify.restype = ctypes.c_int


def _require_argon2():
    if _argon2 is None:
        raise RuntimeError("Argon2 library is not available")


def hash_password(password):
    if not isinstance(password, str) or len(password) < 12:
        raise ValueError("Password must contain at least 12 characters")
    _require_argon2()

    pwd = password.encode("utf-8")
    salt = os.urandom(ARGON2_SALT_LEN)
    out = ctypes.create_string_buffer(ARGON2_ENCODED_LEN)

    rc = _argon2.argon2id_hash_encoded(
        ARGON2_T_COST, ARGON2_M_COST, ARGON2_PARALLELISM,
        pwd, len(pwd), salt, len(salt),
        ARGON2_HASH_LEN, out, ARGON2_ENCODED_LEN,
    )
    if rc != ARGON2_OK:
        raise RuntimeError(f"Argon2 hashing failed with code {rc}")
    return out.value.decode("ascii")


def _verify_argon2(password, stored_hash):
    _require_argon2()
    pwd = password.encode("utf-8")
    rc = _argon2.argon2id_verify(stored_hash.encode("ascii"), pwd, len(pwd))
    return rc == ARGON2_OK


def _verify_scrypt(password, stored_hash):
    try:
        algorithm, n, r, p, salt_text, key_text = stored_hash.split("$")
        if algorithm != "scrypt":
            return False

        n, r, p = int(n), int(r), int(p)
        if n < 2 or n > 1048576 or n & (n - 1):
            return False
        if r < 1 or r > 32 or p < 1 or p > 16:
            return False

        salt = base64.b64decode(salt_text, validate=True)
        expected_key = base64.b64decode(key_text, validate=True)
        if len(salt) != 16 or len(expected_key) != SCRYPT_LENGTH:
            return False

        actual_key = hashlib.scrypt(
            password.encode("utf-8"), salt=salt,
            n=n, r=r, p=p, dklen=SCRYPT_LENGTH,
        )
        return hmac.compare_digest(actual_key, expected_key)
    except (ValueError, TypeError, AttributeError):
        return False


def verify_password(password, stored_hash):
    try:
        if stored_hash.startswith("$argon2id$"):
            return _verify_argon2(password, stored_hash)
        if stored_hash.startswith("scrypt$"):
            return _verify_scrypt(password, stored_hash)
        return False
    except (ValueError, TypeError, AttributeError, RuntimeError):
        return False


def needs_rehash(stored_hash):
    return not stored_hash.startswith("$argon2id$")
