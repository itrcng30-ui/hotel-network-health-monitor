# Hotel Network Health Monitor

Early open-source prototype for authorized hotel IT administrators. Python 3.10+ with standard library and Tkinter.

## Getting started
On Windows, install Python from python.org, then open a terminal in this directory:
```powershell
Copy-Item config.example.json config.json
python dashboard.py
```
Edit config.json locally to list authorized TCP services. For CSV reporting, run python monitor.py. Backup entries require name, path and a trusted sha256 digest.

## Tests
Run python -m unittest -v.

TCP reachability does not prove device uptime or security. Never commit real network configurations, backup paths, credentials or reports. This prototype has not been validated on a live hotel network or Windows. Automatic alerts and scheduling are planned, not implemented.

Contributions and reproducible bug reports are welcome.
