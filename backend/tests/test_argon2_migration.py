import base64
import hashlib
import os
import unittest
from backend.app.security import hash_password, verify_password, needs_rehash


def legacy_scrypt(password):
    salt = os.urandom(16)
    key = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return "scrypt$16384$8$1$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(key).decode()


class Argon2MigrationTests(unittest.TestCase):
    def test_new_hash_uses_argon2id(self):
        self.assertTrue(hash_password("correct-horse-battery").startswith("$argon2id$"))

    def test_correct_argon2_password_is_verified(self):
        stored = hash_password("correct-horse-battery")
        self.assertTrue(verify_password("correct-horse-battery", stored))

    def test_wrong_argon2_password_is_rejected(self):
        stored = hash_password("correct-horse-battery")
        self.assertFalse(verify_password("wrong-horse-battery", stored))

    def test_legacy_scrypt_hash_still_verifies(self):
        legacy = legacy_scrypt("legacy-password-123")
        self.assertTrue(verify_password("legacy-password-123", legacy))
        self.assertFalse(verify_password("wrong-password-123", legacy))

    def test_needs_rehash_for_legacy_only(self):
        legacy = legacy_scrypt("legacy-password-123")
        modern = hash_password("modern-password-123")
        self.assertTrue(needs_rehash(legacy))
        self.assertFalse(needs_rehash(modern))


if __name__ == "__main__":
    unittest.main()
