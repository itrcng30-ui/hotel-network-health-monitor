import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from monitor import check, digest, run_checks

class MonitorTests(unittest.TestCase):
    def test_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample"
            path.write_bytes(b"hello")
            self.assertEqual(digest(path), hashlib.sha256(b"hello").hexdigest())

    @patch("monitor.socket.create_connection", side_effect=OSError)
    def test_unreachable(self, connection):
        self.assertEqual(check("localhost", 8080), "unreachable")

    def test_empty_config(self):
        self.assertEqual(run_checks({}), [])

if __name__ == "__main__":
    unittest.main()
