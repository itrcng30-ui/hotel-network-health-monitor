import argparse
import csv
import json
import socket
import hashlib
from datetime import datetime, timezone
from pathlib import Path

def check(host, port, timeout=3):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return 'reachable'
    except OSError:
        return 'unreachable'

def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()

def run_checks(config):
    rows = []
    now = datetime.now(timezone.utc).isoformat()
    for d in config.get('devices', []):
        rows.append([now, d['name'], 'TCP', check(d['host'], int(d['port']))])
    for b in config.get('backups', []):
        try:
            status = 'match' if digest(b['path']) == b['sha256'].lower() else 'mismatch'
        except OSError:
            status = 'unreadable'
        rows.append([now, b['name'], 'SHA256', status])
    return rows

def main():
    p = argparse.ArgumentParser(description='Authorized network service and backup checks')
    p.add_argument('--config', default='config.json')
    p.add_argument('--report', default='report.csv')
    a = p.parse_args()
    rows = run_checks(json.loads(Path(a.config).read_text(encoding='utf-8')))
    with open(a.report, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['utc','name','check','status'])
        w.writerows(rows)
    for row in rows:
        print(*row)

if __name__ == '__main__':
    main()
