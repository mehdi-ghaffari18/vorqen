import unittest
from backend.app.security import hash_password, verify_password


class PasswordSecurityTests(unittest.TestCase):

    def test_hash_is_not_plaintext(self):
        password = "VORQEN-Strong-Test-2026!"
        stored = hash_password(password)
        self.assertNotEqual(stored, password)
        self.assertTrue(stored.startswith("$argon2id$"))

    def test_random_salt_produces_different_hashes(self):
        password = "VORQEN-Strong-Test-2026!"
        self.assertNotEqual(hash_password(password), hash_password(password))

    def test_correct_password_is_verified(self):
        password = "VORQEN-Strong-Test-2026!"
        self.assertTrue(verify_password(password, hash_password(password)))

    def test_wrong_password_is_rejected(self):
        stored = hash_password("VORQEN-Strong-Test-2026!")
        self.assertFalse(verify_password("WrongPassword-2026!", stored))

    def test_short_password_is_rejected(self):
        with self.assertRaises(ValueError):
            hash_password("short")

    def test_malformed_hash_is_rejected(self):
        self.assertFalse(verify_password("SomePassword123!", "invalid-hash"))

    def test_unknown_algorithm_is_rejected(self):
        self.assertFalse(verify_password(
            "SomePassword123!", "argon2$16384$8$1$invalid$invalid"
        ))


if __name__ == "__main__":
    unittest.main(verbosity=2)
