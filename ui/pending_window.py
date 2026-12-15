"""ui/pending_window.py - Scanner inbox: a filing queue for scans waiting in the watch folder.

Left: the scans waiting. Right: the selected scan, large, with the filing form beside it.
Save and next files it and moves straight on to the next scan."""
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from services import ArchiveError
from ui import theme
from ui.add_dialog import DocumentPanel, open_with_default_app
from ui.type_dialogs import _center

REFRESH_MS = 4000


def _size_text(n):
    return f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB"


class PendingWindow(tk.Toplevel):
    """Not modal: it can stay open while you work. on_change(doc_id) is called after a document is filed
    (doc_id None when only the list changed)."""

    def __init__(self, parent, archive, on_change=None):
        super().__init__(parent)
        self.archive = archive
        self.on_change = on_change
        self._by_iid = {}
        self._after_id = None
        self._filing = False                 # kept for compatibility: True pauses the auto refresh
        self.panel = None
        self._panel_paths = ()
        self._prefill = None
        self._quiet = False                  # selection changes made by code, not the user
        self._files = []

        self.title("Scanner inbox")
        self.transient(parent.winfo_toplevel())
        self.geometry("1380x840")
        self.minsize(1120, 680)
        self.configure(bg=theme.BG)
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Escape>", lambda e: self._close())
        _center(self, parent.winfo_toplevel())
        self.reload()
        self._schedule()
        if self.archive.get_watch_folder() is None:
            self.after(200, self._first_run)

    # ------------------------------------------------------------ layout
    def _build(self):
        head = ttk.Frame(self, style="Surface.TFrame", padding=(18, 12))
        head.pack(fill="x")
        titles = ttk.Frame(head, style="Surface.TFrame")
        titles.pack(side="left")
        ttk.Label(titles, text="Scanner inbox", style="Title.TLabel").pack(anchor="w")
        self.info_var = tk.StringVar()
        ttk.Label(titles, textvariable=self.info_var, style="SurfaceMuted.TLabel").pack(anchor="w")
        ttk.Button(head, text="Close", command=self._close).pack(side="right")
        self.restore_btn = ttk.Button(head, text="Restore dismissed", command=self.restore_dismissed)
        self.restore_btn.pack(side="right", padx=8)
        ttk.Button(head, text="Change folder...", command=self.choose_folder).pack(side="right")
        self.folder_var = tk.StringVar()
        ttk.Label(head, textvariable=self.folder_var, style="SurfaceMuted.TLabel").pack(side="right", padx=12)
        tk.Frame(self, height=1, bg=theme.BORDER).pack(fill="x")

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)

        # ---- the queue (fixed width on the left)
        left = ttk.Frame(body, style="Sidebar.TFrame", padding=(12, 12))
        left.pack(side="left", fill="y")
        tk.Frame(body, width=1, bg=theme.BORDER).pack(side="left", fill="y")
        ttk.Label(left, text="WAITING TO BE FILED", style="Section.TLabel").pack(anchor="w", pady=(0, 6))
        lf = tk.Frame(left, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.BORDER)
        lf.pack(fill="both", expand=True)
        cols = ("name", "scanned")
        self.tree = ttk.Treeview(lf, columns=cols, show="headings", selectmode="extended")
        for col, text, w, stretch in (("name", "File", 170, True), ("scanned", "Scanned", 100, False)):
            self.tree.heading(col, text=text, anchor="w")
            self.tree.column(col, width=w, minwidth=60, stretch=stretch, anchor="w")
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", lambda e: self.open_selected())
        btns = ttk.Frame(left, style="Sidebar.TFrame")
        btns.pack(fill="x", pady=(8, 0))
        self.open_btn = ttk.Button(btns, text="Open", command=self.open_selected)
        self.open_btn.pack(side="left")
        self.dismiss_btn = ttk.Button(btns, text="Dismiss", command=self.dismiss_selected)
        self.dismiss_btn.pack(side="left", padx=6)
        ttk.Label(left, text="Select several scans with Ctrl or Shift to file them together as one document. "
                  "Dismissed scans stay in the folder but are no longer listed.",
                  style="SidebarMuted.TLabel", wraplength=270, justify="left").pack(anchor="w", pady=(10, 0))

        # ---- the filing form (or a message when there is nothing to file)
        self.holder = ttk.Frame(body)
        self.holder.pack(side="left", fill="both", expand=True)
        self.empty = ttk.Frame(self.holder, padding=40)
        self.empty_title = tk.StringVar()
        self.empty_text = tk.StringVar()
        ttk.Label(self.empty, textvariable=self.empty_title, style="H1.TLabel").pack(anchor="w")
        ttk.Label(self.empty, textvariable=self.empty_text, style="Muted.TLabel", wraplength=560,
                  justify="left").pack(anchor="w", pady=(6, 14))
        self.empty_btn = ttk.Button(self.empty, text="Choose scanner folder...", style="Accent.TButton",
                                    command=self.choose_folder)
        self.body = body

    @staticmethod
    def _safe(fn):
        try:
            fn()
        except tk.TclError:
            pass

    # ------------------------------------------------------------ refresh
    def _schedule(self):
        self._after_id = self.after(REFRESH_MS, self._tick)

    def _tick(self):
        self._after_id = None
        try:
            if not self._filing and self.grab_current() is None:     # never while a question is open
                self.reload()
            self._schedule()
        except tk.TclError:
            pass

    def reload(self):
        res = self.archive.pending_files()
        self._files = res["files"]
        self.folder_var.set(res["folder"] or "")
        keep = set(self._panel_paths) or {self._by_iid[i]["path"] for i in self.tree.selection() if i in self._by_iid}
        self._quiet = True
        try:
            self.tree.delete(*self.tree.get_children())
            self._by_iid = {}
            for n, f in enumerate(res["files"]):
                iid = str(n)
                self._by_iid[iid] = f
                when = datetime.fromtimestamp(f["modified"]).strftime("%b %d, %H:%M")
                self.tree.insert("", "end", iid=iid, values=(f["name"], when))
                if f["path"] in keep:
                    self.tree.selection_add(iid)
        finally:
            self._quiet = False
        n = len(res["files"])
        if res["error"]:
            self.info_var.set(res["error"])
        elif res["folder"] is None:
            self.info_var.set("Choose the folder your scanner saves to.")
        else:
            msg = f"{n} scan{'s' if n != 1 else ''} waiting to be filed"
            if res["busy"]:
                msg += f"  ·  {res['busy']} still being saved by the scanner"
            self.info_var.set(msg)
        ignored = self.archive.ignored_count()
        self.restore_btn.configure(text=f"Restore dismissed ({ignored})" if ignored else "Restore dismissed",
                                   state="normal" if ignored else "disabled")
        if not self.tree.selection() and self.tree.get_children():
            self._select(self.tree.get_children()[0])
        self._sync_panel(ask=False)

    def _selected(self):
        return [self._by_iid[i] for i in self.tree.selection() if i in self._by_iid]

    def _select(self, iid):
        self._quiet = True
        try:
            self.tree.selection_set(iid)
            self.tree.focus(iid)
            self.tree.see(iid)
        finally:
            self._quiet = False

    def _on_select(self, ev=None):
        if not self._quiet:
            self._sync_panel(ask=True)

    def _sync_panel(self, ask):
        """Show the form for the selected scans. Rebuilds it only when the selection really changed."""
        sel = self._selected()
        state = "normal" if sel else "disabled"
        for b in (self.open_btn, self.dismiss_btn):
            b.configure(state=state)
        paths = tuple(f["path"] for f in sel)
        if paths == self._panel_paths and self.panel is not None:
            return
        if not paths and self.panel is None:
            self._panel_paths = ()
            self._show_empty()
            return
        if ask and self.panel is not None and self.panel.is_dirty():
            if not messagebox.askyesno("Switch scans", "Discard what you typed for this scan?", parent=self):
                self._quiet = True
                try:
                    self.tree.selection_set([i for i, f in self._by_iid.items() if f["path"] in self._panel_paths])
                finally:
                    self._quiet = False
                return
        self._show_panel(paths)

    def _show_panel(self, paths):
        if self.panel is not None:
            self.panel.destroy()
            self.panel = None
        self._panel_paths = paths
        if not paths:
            self._show_empty()
            return
        self.empty.pack_forget()
        has_next = any(f["path"] not in paths for f in self._files)     # another scan left after this one
        self.panel = DocumentPanel(self.holder, self.archive, files=list(paths), prefill=self._prefill,
                                   on_saved=self._after_save, on_skip=self.skip, has_next=has_next)
        self.panel.pack(fill="both", expand=True)

    def _show_empty(self):
        folder = self.archive.get_watch_folder()
        if folder is None:
            self.empty_title.set("No scanner folder yet")
            self.empty_text.set("Choose the folder your scanner saves to. New scans appear here, ready to be filed.")
            self.empty_btn.pack(anchor="w")
        else:
            self.empty_title.set("All caught up" if not self._files else "Select a scan")
            self.empty_text.set(f"New scans saved to {folder} appear here automatically."
                                if not self._files else "Pick a scan on the left to file it.")
            self.empty_btn.pack_forget()
        self.empty.pack(fill="both", expand=True)

    # ------------------------------------------------------------ filing
    def _after_save(self, result):
        """A scan was filed: remember the type for the next one if asked, then move on."""
        self._prefill = result["prefill"] if result["another"] else None
        done = set(self._panel_paths)
        order = [f["path"] for f in self._files]
        after = [p for p in order[max((order.index(p) for p in done if p in order), default=-1) + 1:]
                 if p not in done]
        if self.on_change:
            self.on_change(result["doc_id"])
        self.reload_and_select(after[0] if after else None)

    def reload_and_select(self, path):
        """Reload, then select the scan at path (or the first one left)."""
        self._panel_paths = ()
        self._quiet = True
        try:
            self.tree.selection_remove(self.tree.selection())
        finally:
            self._quiet = False
        res_paths = [f["path"] for f in self.archive.pending_files()["files"]]
        if path in res_paths:
            self._panel_paths = (path,)           # reload() keeps this selected and builds the form
        if self.panel is not None:
            self.panel.destroy()
            self.panel = None
        self.reload()

    def skip(self):
        """Leave this scan in the inbox and go to the next one."""
        ids = list(self.tree.get_children())
        sel = self.tree.selection()
        if not ids:
            return
        last = max(ids.index(i) for i in sel) if sel else -1
        nxt = ids[last + 1] if last + 1 < len(ids) else None
        if nxt is None:
            messagebox.showinfo("Scanner inbox", "That was the last scan in the inbox.", parent=self)
            return
        self.tree.selection_set(nxt)
        self.tree.see(nxt)

    def file_selected(self):
        """Kept for older callers: focus the form for the selected scan."""
        if self.panel is not None:
            self.panel.type_entry.focus_entry()

    # ------------------------------------------------------------ actions
    def _first_run(self):
        if messagebox.askyesno("Scanner inbox", "Choose the folder your scanner saves to now?", parent=self):
            self.choose_folder()

    def choose_folder(self):
        start = self.archive.get_watch_folder()
        folder = filedialog.askdirectory(parent=self, title="Folder your scanner saves to",
                                         initialdir=str(start) if start else None)
        if not folder:
            return
        try:
            self.archive.set_watch_folder(folder)
        except ArchiveError as e:
            messagebox.showerror("Cannot use this folder", str(e), parent=self)
            return
        self.reload()
        if self.on_change:
            self.on_change(None)

    def open_selected(self):
        sel = self._selected()
        if not sel:
            return
        try:
            open_with_default_app(sel[0]["path"])
        except Exception as e:
            messagebox.showerror("Cannot open file", str(e), parent=self)

    def dismiss_selected(self):
        sel = self._selected()
        if not sel:
            return
        if not messagebox.askyesno("Dismiss", f"Dismiss {len(sel)} scan(s)?\n\nThey stay in the scanner folder "
                                   "but will no longer be listed here.", parent=self):
            return
        try:
            self.archive.ignore_files([f["path"] for f in sel])
        except OSError as e:
            messagebox.showerror("Could not dismiss", str(e), parent=self)
        self.reload_and_select(None)
        if self.on_change:
            self.on_change(None)

    def restore_dismissed(self):
        n = self.archive.clear_ignored()
        self.reload()
        if self.on_change:
            self.on_change(None)
        messagebox.showinfo("Restored", f"{n} dismissed scan(s) are listed again.", parent=self)

    def _close(self):
        if self.panel is not None and self.panel.is_dirty():
            if not messagebox.askyesno("Close the inbox", "Discard what you typed for this scan?", parent=self):
                return
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
        self.destroy()
