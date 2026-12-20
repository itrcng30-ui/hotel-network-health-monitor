"""Tkinter desktop dashboard; checks run off the UI thread."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from monitor import VERSION, HEALTHY, load_config, run_checks, changes, write_report


def main():
    root = tk.Tk()
    root.title(f"Hotel Network Health Monitor {VERSION}")
    root.geometry("900x560")
    root.minsize(660, 400)
    root.configure(padx=16, pady=16)
    config_path = tk.StringVar(value=str(Path("config.json").resolve()))
    auto = tk.BooleanVar(value=False)
    interval = tk.StringVar(value="60")
    status = tk.StringVar(value="Choose a configuration and run checks.")
    summary = tk.StringVar(value="No results yet")
    results = queue.Queue()
    latest, prior = [], {}
    busy, timer = False, None

    ttk.Label(root, text="Network Health Monitor", font=("Segoe UI", 20, "bold")).pack(anchor="w")
    controls = ttk.Frame(root)
    controls.pack(fill="x", pady=(12, 8))
    ttk.Label(controls, text="Configuration").pack(side="left")
    entry = ttk.Entry(controls, textvariable=config_path)
    entry.pack(side="left", fill="x", expand=True, padx=8)

    def choose():
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if path:
            config_path.set(path)

    ttk.Button(controls, text="Browse", command=choose).pack(side="left")
    ttk.Label(root, textvariable=summary, font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=5)
    table = ttk.Frame(root)
    table.pack(fill="both", expand=True)
    tree = ttk.Treeview(table, columns=("name", "check", "status"), show="headings")
    for col, title, width in (("name", "Check name", 300), ("check", "Type", 100), ("status", "Status", 160)):
        tree.heading(col, text=title)
        tree.column(col, width=width, anchor="w")
    tree.tag_configure("ok", foreground="#136b39")
    tree.tag_configure("issue", foreground="#a52c22")
    scroll = ttk.Scrollbar(table, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    ttk.Label(root, text="Recent status changes").pack(anchor="w", pady=(10, 3))
    alerts = tk.Listbox(root, height=5)
    alerts.pack(fill="x")
    actions = ttk.Frame(root)
    actions.pack(fill="x", pady=10)

    def cancel_timer():
        nonlocal timer
        if timer is not None:
            root.after_cancel(timer)
            timer = None

    def refresh():
        nonlocal busy
        cancel_timer()
        if busy:
            return
        busy = True
        run_button.configure(state="disabled")
        status.set("Checks running...")
        selected = config_path.get()
        def worker():
            try:
                results.put((run_checks(load_config(selected)), None))
            except (ValueError, OSError) as exc:
                results.put(([], str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def schedule():
        nonlocal timer
        cancel_timer()
        if auto.get() and not busy:
            try:
                seconds = int(interval.get())
                if seconds < 15:
                    raise ValueError()
            except ValueError:
                auto.set(False)
                status.set("Automatic checks require an interval of at least 15 seconds.")
                return
            timer = root.after(seconds * 1000, refresh)

    def export():
        if not latest:
            messagebox.showinfo("Export", "Run checks first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            if Path(path).resolve() == Path(config_path.get()).resolve():
                messagebox.showerror("Export failed", "Do not overwrite your configuration.")
                return
            try:
                write_report(path, latest)
                status.set("CSV report saved.")
            except OSError as exc:
                messagebox.showerror("Export failed", str(exc))

    def poll():
        nonlocal busy, latest, prior
        try:
            rows, error = results.get_nowait()
        except queue.Empty:
            pass
        else:
            busy = False
            run_button.configure(state="normal")
            if error:
                latest = []
                tree.delete(*tree.get_children())
                summary.set("No current results")
                status.set(f"Check failed: {error}")
            else:
                latest = rows
                tree.delete(*tree.get_children())
                good = 0
                for row in rows:
                    healthy = row[-1] in HEALTHY
                    good += healthy
                    tree.insert("", "end", values=row[1:], tags=("ok" if healthy else "issue",))
                summary.set(f"{len(rows)} checks  |  {good} healthy  |  {len(rows)-good} issues")
                events, prior = changes(rows, prior)
                for event in events:
                    alerts.insert(0, event)
                while alerts.size() > 100:
                    alerts.delete(tk.END)
                status.set("Check completed.")
            schedule()
        root.after(150, poll)

    run_button = ttk.Button(actions, text="Run checks", command=refresh)
    run_button.pack(side="left")
    ttk.Button(actions, text="Export CSV", command=export).pack(side="left", padx=8)
    ttk.Checkbutton(actions, text="Automatic checks", variable=auto, command=schedule).pack(side="left", padx=8)
    ttk.Entry(actions, textvariable=interval, width=6).pack(side="left")
    ttk.Label(actions, text="seconds").pack(side="left", padx=3)
    ttk.Label(root, textvariable=status, wraplength=750).pack(anchor="w")
    root.after(150, poll)
    root.mainloop()


if __name__ == "__main__":
    main()
