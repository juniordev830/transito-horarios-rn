"""Diagnostics should not reproduce private input in malformed arguments."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).with_name("app.py")
DATA = json.dumps({"faixas": [{"hora": "07:00", "tempos": [20]}]}).encode()
PRIVATE = "FICTITIOUS_PRIVATE_ADDRESS"


class PrivacyCLI(unittest.TestCase):
    def test_bad_numeric_arguments_do_not_echo_supplied_values(self):
        for flag in ("--ate-mediana", "--minimo-observacoes"):
            with self.subTest(flag=flag):
                result = subprocess.run(
                    [sys.executable, str(APP), "-", "--sem-links", flag, PRIVATE],
                    input=DATA, capture_output=True, timeout=5,
                )
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertIn(flag.encode(), result.stderr)
                self.assertNotIn(PRIVATE.encode(), result.stderr)

    def test_unrecognized_argument_is_private(self):
        result = subprocess.run(
            [sys.executable, str(APP), "-", "--sem-links", PRIVATE],
            input=DATA, capture_output=True, timeout=5,
        )
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertNotIn(PRIVATE.encode(), result.stderr)
        self.assertIn(b"--help", result.stderr)

    def test_invalid_encoding_has_generic_diagnostic(self):
        result = subprocess.run(
            [sys.executable, str(APP), "-", "--sem-links"],
            input=b'{"faixas": "\xff"}', capture_output=True, timeout=5,
        )
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertNotIn(b"0xff", result.stderr)
        self.assertIn(b"UTF", result.stderr)


if __name__ == "__main__":
    unittest.main()
