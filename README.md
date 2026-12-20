# Hotel Network Health Monitor

A lightweight, MIT-licensed utility for IT administrators to check explicitly configured TCP services and verify backup file integrity. Version 0.2.0 is an early development release. No cloud service, credentials, automatic discovery, or third-party Python packages are required.

## Features

- TCP reachability checks for configured hosts and ports.
- SHA-256 verification against a trusted known-good digest.
- Desktop dashboard built with Tkinter, manual checks, optional repeating checks, and status-change alerts.
- CSV export, including command-line recurring reports.
- Configuration validation and local-only processing.

## Quick start (Windows)

Install Python 3.10 or later with Tkinter. Extract the repository ZIP, open PowerShell in the extracted folder, then run:

```powershell
Copy-Item config.example.json config.json
python dashboard.py
```

The example uses only loopback. To test a reachable service, start `python -m http.server 8765 --bind 127.0.0.1` in a separate terminal, then press **Run checks** in the dashboard. Stop the local HTTP server with Ctrl+C when done.

To run the command-line monitor:

```powershell
python monitor.py --config config.json --report report.csv
python monitor.py --config config.json --report report.csv --interval 60
```

The repeated mode creates a fresh report at startup and appends subsequent results. Stop with Ctrl+C. A single run returns 0 when all checks are healthy, 1 if any check fails, or 2 for configuration or file errors. The interval is the wait after each round of checks.

## Local configuration

Edit your private `config.json` only. A device entry has a unique `name`, `host`, and integer `port`. A backup entry has a unique `name`, `path`, and `sha256` (64 hexadecimal digits from a trusted baseline). Generate a baseline only from a known-good file, for example with PowerShell's Get-FileHash.

## Tests

```
python -m unittest -v
```

Tests exercise loopback connectivity, hashing, configuration validation, report export and alert transitions. No real hotel systems are needed.

## Privacy, safety and limitations

Use only on devices and files you are authorized to monitor. Do not commit internal addresses, names, invoices, credentials, backup paths, actual configuration, or output reports. The example is synthetic. CSVs and common local configuration files are gitignored, but always review staged changes for sensitive data.

TCP reachability is not proof of uptime or security. Hash matching is not proof that a backup can be restored. Hash checks read entire files and may be slow. The GUI and auto-refresh have not yet been validated on Windows or a production hotel network. Alerts are local dashboard/status-transition messages, not email or SMS. Reports are local and not encrypted by the program.

## Contributing

Small, reproducible issues, review and tests using synthetic data are welcome. Please never attach sensitive configurations or real business data. This is a new project; community adoption and production usage have not been established.
