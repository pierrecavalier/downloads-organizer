"""Graphical window (tkinter, bundled with Python)."""
from __future__ import annotations

import argparse
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..analysis import Plan, analyze
from ..config import SMALL_FILES_DIR
from ..operations import apply, undo
from ..utils import human_date, human_size


class App:
    def __init__(self, root: tk.Tk, args: argparse.Namespace):
        self.root = root
        self.similarity = args.similarity
        self.plan: Plan | None = None

        self.v_folder = tk.StringVar(value=str(args.folder))
        self.v_small = tk.DoubleVar(value=args.small)
        self.v_large = tk.DoubleVar(value=args.large)
        self.v_days = tk.IntVar(value=args.days)
        self.v_installer_days = tk.IntVar(value=args.installer_days)
        self.v_permanent = tk.BooleanVar(value=False)
        self.v_duplicates = tk.BooleanVar(value=not args.keep_duplicates)
        self.v_status = tk.StringVar(value="Pick a folder, then click \"Analyze\".")

        root.title("Downloads Organizer")
        root.geometry("980x620")
        root.minsize(760, 420)
        self._build_settings()
        self._build_preview()
        self._build_buttons()

    # ---------------------------------------------------------------- widgets
    def _build_settings(self) -> None:
        f = ttk.Frame(self.root, padding=10)
        f.pack(fill="x")
        ttk.Label(f, text="Folder:").grid(row=0, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.v_folder).grid(row=0, column=1, columnspan=5, sticky="ew", padx=5)
        ttk.Button(f, text="Browse…", command=self._browse).grid(row=0, column=6)
        f.columnconfigure(1, weight=1)

        pad = {"pady": (8, 0)}
        ttk.Label(f, text="Small if under (MB):").grid(row=1, column=0, sticky="w", **pad)
        ttk.Spinbox(f, from_=1, to=10000, textvariable=self.v_small, width=7).grid(row=1, column=1, sticky="w", **pad)
        ttk.Label(f, text="Large if over (MB):").grid(row=1, column=2, sticky="e", **pad)
        ttk.Spinbox(f, from_=1, to=100000, textvariable=self.v_large, width=7).grid(row=1, column=3, sticky="w", padx=5, **pad)
        ttk.Label(f, text="Unused for (days):").grid(row=1, column=4, sticky="e", **pad)
        ttk.Spinbox(f, from_=1, to=3650, textvariable=self.v_days, width=6).grid(row=1, column=5, sticky="w", padx=5, **pad)
        ttk.Checkbutton(f, text="Delete permanently (otherwise: trash)",
                        variable=self.v_permanent).grid(row=2, column=0, columnspan=4, sticky="w", **pad)
        ttk.Label(f, text="Installers unused for (days):").grid(row=2, column=4, sticky="e", **pad)
        ttk.Spinbox(f, from_=1, to=3650, textvariable=self.v_installer_days, width=6).grid(row=2, column=5, sticky="w", padx=5, **pad)
        ttk.Checkbutton(f, text="Remove identical copies such as \"file (1)\" or \"folder (2)\"",
                        variable=self.v_duplicates).grid(row=3, column=0, columnspan=4, sticky="w", **pad)

    def _build_preview(self) -> None:
        f = ttk.Frame(self.root, padding=(10, 0))
        f.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(f, columns=("size", "date", "action"), show="tree headings")
        for col, title, width, anchor in (("#0", "File", 420, "w"),
                                          ("size", "Size", 90, "e"),
                                          ("date", "Last used", 130, "center"),
                                          ("action", "Action", 280, "w")):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor=anchor)
        sb = ttk.Scrollbar(f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _build_buttons(self) -> None:
        f = ttk.Frame(self.root, padding=10)
        f.pack(fill="x")
        ttk.Label(f, textvariable=self.v_status).pack(side="left")
        ttk.Button(f, text="Undo last run", command=self.undo).pack(side="right", padx=4)
        ttk.Button(f, text="Apply", command=self.apply).pack(side="right", padx=4)
        ttk.Button(f, text="Analyze", command=self.analyze).pack(side="right", padx=4)

    # ---------------------------------------------------------------- actions
    def _browse(self) -> None:
        d = filedialog.askdirectory(initialdir=self.v_folder.get())
        if d:
            self.v_folder.set(d)

    def _settings(self) -> dict | None:
        try:
            s = {"small_mb": float(self.v_small.get()), "large_mb": float(self.v_large.get()),
                 "days": int(self.v_days.get()), "installer_days": int(self.v_installer_days.get()),
                 "remove_duplicates": bool(self.v_duplicates.get())}
        except (tk.TclError, ValueError):
            messagebox.showerror("Settings", "Thresholds must be numbers.")
            return None
        if s["small_mb"] >= s["large_mb"]:
            messagebox.showerror("Settings", "The \"small\" threshold must be lower than the \"large\" one.")
            return None
        return s

    def _clear(self) -> None:
        self.plan = None
        self.tree.delete(*self.tree.get_children())

    def analyze(self) -> None:
        s = self._settings()
        if not s:
            return
        try:
            plan = analyze(Path(self.v_folder.get()), similarity=self.similarity, **s)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return
        self._clear()
        self.plan = plan
        self._show(plan)

    def _show(self, plan: Plan) -> None:
        t = self.tree
        n1 = t.insert("", "end", open=True, text=f"📁 Small files to move ({len(plan.to_move)})")
        for group, actions in plan.by_group():
            parent = n1
            if group:
                parent = t.insert(n1, "end", open=True, text=f"🗂 {group} ({len(actions)})",
                                  values=("", "", f"→ {SMALL_FILES_DIR}/{group}/"))
            for a in actions:
                t.insert(parent, "end", text=a.source.name,
                         values=(human_size(a.size), human_date(a.last_used),
                                 "" if group else f"→ {SMALL_FILES_DIR}/"))

        dele = plan.to_delete
        total = sum(a.size for a in dele)
        action = "delete" if self.v_permanent.get() else "trash"
        n2 = t.insert("", "end", open=True,
                      text=f"🗑 Unused items to delete ({len(dele)} — {human_size(total)})")
        for a in dele:
            icon = "📁 " if a.source.is_dir() else ""
            why = f"same as \"{a.duplicate_of}\"" if a.duplicate_of else a.reason
            t.insert(n2, "end", text=icon + str(a.source.relative_to(plan.folder)),
                     values=(human_size(a.size), human_date(a.last_used), f"{action} ({why})"))
        self.v_status.set(f"{len(plan.to_move)} to move, {len(dele)} to delete "
                          f"({human_size(total)} to free). Nothing changed yet.")

    def apply(self) -> None:
        plan = self.plan
        if plan is None or not plan.actions:
            messagebox.showinfo("Nothing to do", "Run an analysis first.")
            return
        permanent = self.v_permanent.get()
        msg = f"Move {len(plan.to_move)} small file(s)"
        if plan.to_delete:
            where = "PERMANENTLY (cannot be undone)" if permanent else "to the trash"
            msg += f"\nand delete {len(plan.to_delete)} unused item(s) {where}"
        if not messagebox.askyesno("Confirm", msg + "?", icon="warning" if permanent else "question"):
            return
        errors: list[str] = []
        result = apply(plan, permanent=permanent,
                       log=lambda m: errors.append(m) if "ERROR" in m else None)
        self._clear()
        self.v_status.set(f"Done: {result['moved']} moved, {result['deleted']} deleted, "
                          f"{human_size(result['bytes_freed'])} freed.")
        if errors:
            messagebox.showwarning("Errors", "\n".join(errors[:20]))

    def undo(self) -> None:
        if not messagebox.askyesno(
                "Undo", "Put the files from the last run back where they were?\n"
                        "(Deleted files are not affected: restore them from the trash.)"):
            return
        messages: list[str] = []
        undo(Path(self.v_folder.get()), log=messages.append)
        self._clear()
        self.v_status.set(messages[-1] if messages else "")


def run(args: argparse.Namespace) -> None:
    root = tk.Tk()
    App(root, args)
    root.mainloop()
