import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from monitor import run_checks

def main():
    root = tk.Tk()
    root.title("Hotel Network Health Monitor")
    root.geometry("780x420")
    tree = ttk.Treeview(root, columns=("name", "check", "status"), show="headings")
    for col in ("name", "check", "status"):
        tree.heading(col, text=col.title())
    tree.pack(fill="both", expand=True, padx=12, pady=12)
    status = tk.StringVar(value="Ready")
    def refresh():
        button.config(state="disabled")
        status.set("Checking configured services...")
        def worker():
            try:
                rows = run_checks(json.loads(Path("config.json").read_text(encoding="utf-8")))
                result = (rows, None)
            except Exception as exc:
                result = ([], str(exc))
            results.put(result)
        threading.Thread(target=worker, daemon=True).start()
    import queue
    results = queue.Queue()
    def poll():
        try:
            rows, error = results.get_nowait()
        except queue.Empty:
            pass
        else:
            button.config(state="normal")
            if error:
                status.set("Check failed")
                messagebox.showerror("Check failed", error)
            else:
                tree.delete(*tree.get_children())
                for row in rows:
                    tree.insert("", "end", values=row[1:])
                status.set(f"Completed {len(rows)} checks")
        root.after(150, poll)
    button = ttk.Button(root, text="Run checks", command=refresh)
    button.pack(pady=6)
    ttk.Label(root, textvariable=status).pack(pady=6)
    root.after(150, poll)
    root.mainloop()

if __name__ == "__main__":
    main()
