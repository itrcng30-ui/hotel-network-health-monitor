"""Local-only monitoring of explicitly configured services and backup files."""
import argparse
import csv
import hashlib
import hmac
import json
import re
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.2.0"
HEADER = ["utc", "name", "check", "status"]
HEALTHY = {"reachable", "match"}


def load_config(path):
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")
    names = set()
    for section in ("devices", "backups"):
        entries = config.get(section, [])
        if not isinstance(entries, list):
            raise ValueError(f"{section} must be a list")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"Each entry in {section} must be an object")
            name = entry.get("name")
            if not isinstance(name, str) or not name.strip() or name in names:
                raise ValueError("Each check needs a unique, nonempty name")
            names.add(name)
            if section == "devices":
                host, port = entry.get("host"), entry.get("port")
                if not isinstance(host, str) or not host.strip():
                    raise ValueError(f"{name}: host is required")
                if type(port) is not int or not 1 <= port <= 65535:
                    raise ValueError(f"{name}: port must be an integer from 1 to 65535")
            else:
                path_value, sha = entry.get("path"), entry.get("sha256")
                if not isinstance(path_value, str) or not path_value.strip():
                    raise ValueError(f"{name}: backup path is required")
                if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
                    raise ValueError(f"{name}: trusted SHA-256 must contain 64 hex digits")
    return config


def check(host, port, timeout=3):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return "reachable"
    except OSError:
        return "unreachable"


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def run_checks(config):
    rows = []
    for d in config.get("devices", []):
        status = check(d["host"], d["port"])
        rows.append([utc_now(), d["name"], "TCP", status])
    for b in config.get("backups", []):
        try:
            status = "match" if hmac.compare_digest(digest(b["path"]), b["sha256"].lower()) else "mismatch"
        except OSError:
            status = "unreadable"
        rows.append([utc_now(), b["name"], "SHA256", status])
    return rows


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def csv_safe(value):
    """Prevent formula execution when user-defined labels are opened in spreadsheets."""
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def write_report(path, rows, append=False):
    path = Path(path)
    needs_header = not append or not path.exists() or path.stat().st_size == 0
    with path.open("a" if append else "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if needs_header:
            writer.writerow(HEADER)
        writer.writerows([csv_safe(str(value)) for value in row] for row in rows)


def changes(rows, prior):
    """Alert on initial failures and transitions; return events and current state."""
    events, current = [], {}
    for stamp, name, kind, state in rows:
        key = (name, kind)
        before = prior.get(key)
        current[key] = state
        if before != state and (state not in HEALTHY or before is not None):
            events.append(f"{stamp} {name} [{kind}]: {before or 'unknown'} -> {state}")
    return events, current


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", default="config.json")
    p.add_argument("--report", default="report.csv")
    p.add_argument("--interval", type=int, default=0, help="Repeat every N seconds after checks (minimum 15); 0 runs once")
    p.add_argument("--version", action="version", version=VERSION)
    a = p.parse_args(argv)
    if a.interval != 0 and a.interval < 15:
        p.error("--interval must be 0 or at least 15 seconds")
    if Path(a.config).resolve() == Path(a.report).resolve():
        p.error("Report must not overwrite configuration")
    prior, first = {}, True
    try:
        while True:
            config = load_config(a.config)
            rows = run_checks(config)
            write_report(a.report, rows, append=bool(a.interval and not first))
            events, prior = changes(rows, prior)
            for row in rows:
                print(*row, flush=True)
            for event in events:
                print("ALERT:", event, file=sys.stderr, flush=True)
            first = False
            if not a.interval:
                return 1 if any(row[-1] not in HEALTHY for row in rows) else 0
            time.sleep(a.interval)
    except (ValueError, OSError) as exc:
        print(f"Monitor error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
