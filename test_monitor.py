import csv
import hashlib
import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from monitor import check, digest, run_checks, load_config, write_report, changes, main


class MonitorTests(unittest.TestCase):
    def test_reachable_loopback(self):
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            server.listen()
            self.assertEqual(check("127.0.0.1", server.getsockname()[1]), "reachable")

    @patch("monitor.socket.create_connection", side_effect=OSError)
    def test_unreachable(self, connection):
        self.assertEqual(check("localhost", 8080), "unreachable")

    def test_hash_states(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample"
            path.write_bytes(b"hello")
            sha = hashlib.sha256(b"hello").hexdigest()
            self.assertEqual(digest(path), sha)
            cfg = {"backups": [{"name": "test", "path": str(path), "sha256": sha}]}
            self.assertEqual(run_checks(cfg)[0][-1], "match")
            path.write_bytes(b"changed")
            self.assertEqual(run_checks(cfg)[0][-1], "mismatch")
            path.unlink()
            self.assertEqual(run_checks(cfg)[0][-1], "unreadable")

    def test_empty_config(self):
        self.assertEqual(run_checks({}), [])

    def test_invalid_configs(self):
        invalid = [
            [], {"devices": "bad"}, {"devices": [{"name": "X", "host": "localhost", "port": 0}]},
            {"devices": [{"name": "X", "host": "localhost", "port": True}]},
            {"backups": [{"name": "X", "path": "example", "sha256": "bad"}]},
            {"devices": [{"name": "X", "host": "localhost", "port": 80}] * 2},
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cfg.json"
            for cfg in invalid:
                with self.subTest(cfg=cfg):
                    path.write_text(json.dumps(cfg), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_config(path)

    def test_csv_append_and_formula_neutralization(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.csv"
            rows = [["today", "=1+1", "TCP", "reachable"]]
            write_report(path, rows)
            write_report(path, rows, append=True)
            with path.open(newline="", encoding="utf-8") as f:
                data = list(csv.reader(f))
            self.assertEqual(len(data), 3)
            self.assertEqual(data[0], ["utc", "name", "check", "status"])
            self.assertEqual(data[1][1], "'=1+1")

    def test_alert_transitions(self):
        rows = [["today", "test", "TCP", "unreachable"]]
        events, state = changes(rows, {})
        self.assertEqual(len(events), 1)
        self.assertEqual(changes(rows, state)[0], [])
        rows[0][-1] = "reachable"
        self.assertEqual(len(changes(rows, state)[0]), 1)
        self.assertEqual(changes(rows, {})[0], [])

    def test_cli_healthy(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = Path(folder) / "cfg.json"
            report = Path(folder) / "report.csv"
            cfg.write_text("{}", encoding="utf-8")
            self.assertEqual(main(["--config", str(cfg), "--report", str(report)]), 0)
            self.assertTrue(report.exists())

    @patch("monitor.check", return_value="unreachable")
    def test_cli_unhealthy(self, check_mock):
        with tempfile.TemporaryDirectory() as folder:
            cfg = Path(folder) / "cfg.json"
            report = Path(folder) / "report.csv"
            cfg.write_text(json.dumps({"devices": [{"name": "test", "host": "127.0.0.1", "port": 8765}]}), encoding="utf-8")
            self.assertEqual(main(["--config", str(cfg), "--report", str(report)]), 1)


if __name__ == "__main__":
    unittest.main()
