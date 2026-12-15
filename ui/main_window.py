"""ui/main_window.py - the main window: sidebar, search bar, results table, preview + details."""
import logging
import subprocess
import sys
import time
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import db
import winstartup
from services import format_value
from ui import theme
from ui.activity_log import ActivityLog
from ui.add_dialog import FILE_TYPES, DocumentDialog, open_with_default_app
from ui.import_dialog import ImportDialog
from ui.pending_window import PendingWindow
from ui.maintenance import CheckDialog, start_backup
from ui.ocr_dialog import OcrDialog
from ui.preview import Preview
from ui.recycle_bin import RecycleBin
from ui.settings_window import SettingsWindow
from ui.tag_manager import TagManager
from ui.type_manager import TypeManager
from ui.web_dialog import WebDialog

log = logging.getLogger("archive")

SORTS = {"Newest added": "added_desc", "Oldest added": "added_asc",
         "Name (A-Z)": "name", "Document date (newest)": "date_desc"}
ALL_TYPES = "All types"
SEARCH_HINT = "Search names, references, tags and text inside scans"


class MainWindow:
    def __init__(self, root, archive):
        self.root = root
        self.archive = archive
        self.sel_tags = set()
        self._type_ids = {}
        self._type_rows = []                  # sidebar type list, same order as self.type_list
        self._tag_names = []
        self._after_id = None
        self._current_id = None
        self._current_files = []
        self._pending_win = None
        self._pending_n = 0
        self._total_docs = 0
        self._thumb_imgs = {}                  # doc id -> PhotoImage (must stay referenced)
        self._thumb_todo = []
        self._thumb_job = None
        self.show_thumbs = tk.BooleanVar(master=root, value=archive.get_setting("show_thumbnails", "1") == "1")
        self.autostart_var = tk.BooleanVar(master=root, value=winstartup.is_enabled())

        if not theme.FONTS:                    # normally done in app.py; tests may build the window directly
            theme.apply(root)
        root.title("Office Document Archive")
        root.geometry("1360x820")
        root.minsize(1080, 640)
        root.configure(bg=theme.BG)
        scale = root.winfo_fpixels("1i") / 96
        self._px = lambda n: int(round(n * scale))
        self._row_h = self._px(30)
        self._thumb_px = max(32, int(44 * scale))
        self.bold = theme.FONTS["bold"]
        self.title_font = theme.FONTS["title"]

        self._build_menu()
        self._build_top()
        self._build_banner()
        self._build_status()
        self._build_body()
        self._bind_keys()
        self._update_title()
        self.refresh_all()
        self._refresh_status_extras()
        self.search_entry.focus_set()
        self.root.after(1500, self._startup_checks)
        self.root.after(2500, self._poll_pending)

    # ------------------------------------------------------------ layout
    def _build_menu(self):
        bar = tk.Menu(self.root)
        file_menu = tk.Menu(bar, tearoff=0)
        file_menu.add_command(label="Add Document...", accelerator="Ctrl+N", command=self.add_document)
        file_menu.add_command(label="Scanner inbox...", command=self.open_pending)
        file_menu.add_command(label="Import folder of scans...", command=self.import_folder)
        file_menu.add_command(label="Export results...", command=self.export_results)
        file_menu.add_command(label="Recycle Bin", command=self.open_recycle_bin)
        file_menu.add_separator()
        file_menu.add_command(label="Back up now", command=self.backup_now)
        file_menu.add_command(label="Settings...", command=self.open_settings)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        bar.add_cascade(label="File", menu=file_menu)
        manage = tk.Menu(bar, tearoff=0)
        manage.add_command(label="Document Types...", command=self.open_type_manager)
        manage.add_command(label="Tags...", command=self.open_tag_manager)
        bar.add_cascade(label="Manage", menu=manage)
        tools = tk.Menu(bar, tearoff=0)
        tools.add_command(label="Index scans (OCR)...", command=self.index_scans)
        tools.add_command(label="Check archive...", command=self.check_archive)
        tools.add_command(label="Activity Log...", command=self.open_activity_log)
        tools.add_command(label="Browser view...", command=self.open_web_dialog)
        tools.add_checkbutton(label="Start with Windows", variable=self.autostart_var, command=self.toggle_autostart)
        bar.add_cascade(label="Tools", menu=tools)
        view = tk.Menu(bar, tearoff=0)
        view.add_command(label="Refresh", accelerator="F5", command=self.refresh_all)
        view.add_command(label="Clear filters", command=self.clear_filters)
        view.add_separator()
        view.add_checkbutton(label="Show thumbnails", variable=self.show_thumbs, command=self.toggle_thumbnails)
        bar.add_cascade(label="View", menu=view)
        helpm = tk.Menu(bar, tearoff=0)
        helpm.add_command(label="About", command=self.about)
        bar.add_cascade(label="Help", menu=helpm)
        self.root.config(menu=bar)

    def _rule(self, parent=None, side="top"):
        """A 1 px divider line."""
        line = tk.Frame(parent or self.root, height=1, bg=theme.BORDER)
        line.pack(fill="x", side=side)
        return line

    def _build_top(self):
        px = self._px
        top = ttk.Frame(self.root, style="Surface.TFrame", padding=(px(16), px(12)))
        top.pack(fill="x")
        # search box with an icon and a hint that disappears while typing
        sbox = ttk.Frame(top, style="Surface.TFrame")
        sbox.pack(side="left", fill="x", expand=True, padx=(0, px(12)))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(sbox, textvariable=self.search_var, style="Search.TEntry",
                                      font=theme.FONTS["base"])
        self.search_entry.pack(fill="x")
        icon = tk.Label(sbox, text="⌕", bg=theme.SURFACE, fg=theme.MUTED, font=theme.FONTS["title"])
        icon.place(x=px(9), rely=0.5, anchor="w")
        self._search_hint = tk.Label(sbox, text=SEARCH_HINT + "   (Ctrl+F)", bg=theme.SURFACE, fg=theme.MUTED,
                                     font=theme.FONTS["base"], cursor="xterm")
        for w in (icon, self._search_hint):
            w.bind("<Button-1>", lambda e: self.search_entry.focus_set())
        self.search_var.trace_add("write", lambda *a: (self._update_search_hint(), self._schedule_refresh()))
        self._update_search_hint()

        ttk.Label(top, text="Type", style="SurfaceMuted.TLabel").pack(side="left", padx=(0, px(6)))
        self.type_var = tk.StringVar(value=ALL_TYPES)
        self.type_cb = ttk.Combobox(top, textvariable=self.type_var, state="readonly", width=24)
        self.type_cb.pack(side="left")
        self.type_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Label(top, text="Sort", style="SurfaceMuted.TLabel").pack(side="left", padx=(px(14), px(6)))
        self.sort_var = tk.StringVar(value="Newest added")
        sort_cb = ttk.Combobox(top, textvariable=self.sort_var, state="readonly", width=22, values=list(SORTS))
        sort_cb.pack(side="left")
        sort_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Button(top, text="+  Add document", style="Accent.TButton",
                   command=self.add_document).pack(side="right")
        self.pending_btn = ttk.Button(top, text="Scanner inbox", command=self.open_pending)
        self.pending_btn.pack(side="right", padx=(px(24), px(8)))
        self._top_rule = self._rule()

    def _update_search_hint(self):
        if self.search_var.get():
            self._search_hint.place_forget()
        else:
            self._search_hint.place(x=self._px(32), rely=0.5, anchor="w")

    def _build_banner(self):
        """Backup reminder strip under the toolbar. Hidden until _startup_checks shows it."""
        px = self._px
        self.banner = ttk.Frame(self.root, style="Warn.TFrame", padding=(px(16), px(8)))
        self.banner_var = tk.StringVar()
        ttk.Label(self.banner, text="⚠", style="WarnBold.TLabel").pack(side="left", padx=(0, px(8)))
        ttk.Label(self.banner, textvariable=self.banner_var, style="WarnBold.TLabel").pack(side="left")
        ttk.Label(self.banner, text="Back up so the archive is safe if this PC fails.",
                  style="Warn.TLabel").pack(side="left", padx=(px(6), 0))
        ttk.Button(self.banner, text="Remind me tomorrow", style="WarnGhost.TButton",
                   command=self.hide_banner).pack(side="right")
        ttk.Button(self.banner, text="Back up now", style="Warn.TButton",
                   command=self._banner_backup).pack(side="right", padx=(0, px(8)))
        self.banner_line = tk.Frame(self.root, height=1, bg=theme.WARN_BORDER)

    def show_banner(self, text):
        self.banner_var.set(text)
        if not self.banner.winfo_ismapped():
            self.banner.pack(fill="x", after=self._top_rule)
            self.banner_line.pack(fill="x", after=self.banner)

    def hide_banner(self):
        self.banner.pack_forget()
        self.banner_line.pack_forget()

    def _banner_backup(self):
        self.hide_banner()
        self.backup_now()

    def _build_status(self):
        px = self._px
        bar = ttk.Frame(self.root, style="Status.TFrame", padding=(px(16), px(5)))
        bar.pack(fill="x", side="bottom")
        self._rule(side="bottom")
        self.status = tk.StringVar()
        self.ocr_status_var = tk.StringVar()
        self.web_status_var = tk.StringVar()
        self.backup_status_var = tk.StringVar()
        ttk.Label(bar, textvariable=self.status, style="Status.TLabel").pack(side="left")
        ttk.Label(bar, textvariable=self.ocr_status_var, style="Status.TLabel").pack(side="left", padx=(px(22), 0))
        ttk.Label(bar, textvariable=self.web_status_var, style="Status.TLabel").pack(side="left", padx=(px(22), 0))
        ttk.Label(bar, textvariable=self.backup_status_var, style="Status.TLabel").pack(side="right")

    def _build_body(self):
        px = self._px
        body = ttk.PanedWindow(self.root, orient="horizontal")
        body.pack(fill="both", expand=True)

        # ---- sidebar: library, document types, tags
        left = ttk.Frame(body, style="Sidebar.TFrame", padding=(px(10), px(14), px(10), px(10)), width=px(236))
        self.nav_btns = {}
        for key, label, cmd in (("all", "All documents", self.clear_filters),
                                ("inbox", "Scanner inbox", self.open_pending),
                                ("needs", "Needs details", self.toggle_needs_details),
                                ("bin", "Recycle Bin", self.open_recycle_bin)):
            b = ttk.Button(left, text=label, style="Nav.TButton", command=cmd)
            b.pack(fill="x", pady=1)
            self.nav_btns[key] = b
        ttk.Label(left, text="DOCUMENT TYPES", style="Section.TLabel").pack(anchor="w", padx=px(10), pady=(px(18), px(4)))
        self.type_list = tk.Listbox(left, height=7, exportselection=False, bg=theme.SIDEBAR,
                                    font=theme.FONTS["base"])
        self.type_list.pack(fill="x", padx=(px(10), 0))
        self.type_list.bind("<ButtonRelease-1>", self._on_type_pick)
        self.type_list.bind("<Return>", self._on_type_pick)

        thead = ttk.Frame(left, style="Sidebar.TFrame")
        thead.pack(fill="x", pady=(px(18), px(4)))
        ttk.Label(thead, text="TAGS", style="Section.TLabel").pack(side="left", padx=px(10))
        self.tag_filter_var = tk.StringVar()
        tag_entry = ttk.Entry(left, textvariable=self.tag_filter_var)
        tag_entry.pack(fill="x", pady=(0, px(6)))
        self.tag_filter_var.trace_add("write", lambda *a: self._refresh_tags())
        lf = ttk.Frame(left, style="Sidebar.TFrame")
        lf.pack(fill="both", expand=True)
        self.tag_list = tk.Listbox(lf, selectmode="multiple", exportselection=False, activestyle="none",
                                   bg=theme.SIDEBAR, font=theme.FONTS["base"])
        tsb = ttk.Scrollbar(lf, orient="vertical", command=self.tag_list.yview)
        self.tag_list.configure(yscrollcommand=tsb.set)
        self.tag_list.pack(side="left", fill="both", expand=True, padx=(px(10), 0))
        tsb.pack(side="left", fill="y")
        self.tag_list.bind("<<ListboxSelect>>", self._on_tag_select)
        body.add(left, weight=0)

        # ---- results: heading, filter chips, table
        mid = ttk.Frame(body, padding=(px(16), px(14), px(16), px(12)))
        head = ttk.Frame(mid)
        head.pack(fill="x")
        self.heading_var = tk.StringVar(value="All documents")
        self.count_var = tk.StringVar()
        ttk.Label(head, textvariable=self.heading_var, style="H1.TLabel").pack(side="left")
        ttk.Label(head, textvariable=self.count_var, style="Muted.TLabel").pack(side="left", padx=(px(10), 0),
                                                                              pady=(px(5), 0))
        self.chips = ttk.Frame(mid)
        self.chips_anchor = ttk.Frame(mid, height=px(10))
        self.chips_anchor.pack(fill="x")
        card = tk.Frame(mid, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.BORDER)
        card.pack(fill="both", expand=True)
        self.table_card = card
        cols = ("name", "type", "ref", "date", "tags", "conf")
        self.tree = ttk.Treeview(card, columns=cols, show="headings", selectmode="browse",
                                 style="Results.Treeview")
        for col, text, w, stretch in (("name", "Name", 240, True), ("type", "Type", 130, False),
                                      ("ref", "Reference", 100, False), ("date", "Doc date", 95, False),
                                      ("tags", "Tags", 150, True), ("conf", "Conf.", 60, False)):
            self.tree.heading(col, text=text, anchor="w")
            self.tree.column(col, width=px(w), minwidth=40, stretch=stretch, anchor="w")
        vsb = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")
        self.tree.tag_configure("needs", foreground=theme.NEEDS_TEXT)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", lambda e: self.open_file())
        self.tree.bind("<Return>", lambda e: self.open_file())
        self.tree.bind("<Delete>", lambda e: self.delete_document())
        self.empty_lbl = tk.Label(card, bg=theme.SURFACE, fg=theme.MUTED, font=theme.FONTS["base"],
                                  text="No documents match.\nTry fewer filters, or press Clear all.")
        self._apply_thumb_mode()
        body.add(mid, weight=3)

        # ---- right pane: document details, or a summary when nothing is selected
        right = ttk.Frame(body, style="Surface.TFrame", width=px(400))
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        self._build_details(right)
        self._build_empty(right)
        body.add(right, weight=1)
        self.body = body
        self._set_buttons(False)
        self.root.after(80, self._set_sashes)

    def _build_details(self, parent):
        px = self._px
        d = ttk.Frame(parent, style="Surface.TFrame", padding=(px(18), px(14), px(18), px(14)))
        d.grid(row=0, column=0, sticky="nsew")
        d.columnconfigure(0, weight=1)
        d.rowconfigure(4, weight=3)
        d.rowconfigure(6, weight=2)
        self.detail_frame = d

        head = ttk.Frame(d, style="Surface.TFrame")
        head.grid(row=0, column=0, sticky="ew")
        head.columnconfigure(0, weight=1)
        self.title_var = tk.StringVar()
        self.title_lbl = ttk.Label(head, textvariable=self.title_var, style="Title.TLabel",
                                   wraplength=px(320), justify="left")
        self.title_lbl.grid(row=0, column=0, sticky="w")
        ttk.Button(head, text="✕", width=3, style="Ghost.TButton",
                   command=self.deselect).grid(row=0, column=1, sticky="ne", padx=(px(6), 0))
        head.bind("<Configure>", lambda e: self.title_lbl.configure(wraplength=max(e.width - px(50), 120)))

        self.badges = ttk.Frame(d, style="Surface.TFrame")
        self.badges.grid(row=1, column=0, sticky="w", pady=(px(8), 0))
        self.type_badge = ttk.Label(self.badges, style="Badge.TLabel")
        self.conf_badge = ttk.Label(self.badges, text="Confidential", style="Conf.TLabel")
        self.needs_badge = ttk.Label(self.badges, text="Needs details", style="Needs.TLabel")

        acts = ttk.Frame(d, style="Surface.TFrame")
        acts.grid(row=2, column=0, sticky="ew", pady=(px(12), px(12)))
        acts.columnconfigure(0, weight=1)
        self.open_btn = ttk.Button(acts, text="Open", style="Accent.TButton", command=self.open_file)
        self.open_btn.grid(row=0, column=0, sticky="ew")
        self.edit_btn = ttk.Button(acts, text="Edit", command=self.edit_document)
        self.edit_btn.grid(row=0, column=1, padx=(px(8), 0))
        self.more_btn = ttk.Button(acts, text="More", command=self._show_more_menu)
        self.more_btn.grid(row=0, column=2, padx=(px(8), 0))
        more = tk.Menu(self.more_btn, tearoff=0)
        more.add_command(label="Show in folder", command=self.show_in_folder)
        more.add_command(label="Edit details...", command=self.edit_document)
        more.add_separator()
        more.add_command(label="Move to Recycle Bin", command=self.delete_document, foreground=theme.DANGER,
                         activeforeground=theme.DANGER)
        self.more_menu = more

        holder = tk.Frame(d, bg=theme.BG)
        holder.grid(row=4, column=0, sticky="nsew")
        self.preview = Preview(holder, width=px(360), height=px(330))
        self.preview.pack(fill="both", expand=True, padx=px(10), pady=px(10))
        self.file_list = tk.Listbox(d, height=3, exportselection=False, bg=theme.STRIPE)
        self.file_list.bind("<<ListboxSelect>>", self._on_file_pick)
        self.file_list.bind("<Double-1>", lambda e: self.open_file())
        self.file_list.grid(row=5, column=0, sticky="ew", pady=(px(6), 0))
        self.file_list.grid_remove()

        dframe = ttk.Frame(d, style="Surface.TFrame")
        dframe.grid(row=6, column=0, sticky="nsew", pady=(px(12), 0))
        self.details = tk.Text(dframe, height=9, wrap="word", state="disabled", relief="flat", cursor="arrow",
                               bg=theme.SURFACE, borderwidth=0, font=theme.FONTS["base"],
                               tabs=(px(118),), spacing1=px(2), spacing3=px(3))
        dsb = ttk.Scrollbar(dframe, orient="vertical", command=self.details.yview)
        self.details.configure(yscrollcommand=dsb.set)
        self.details.pack(side="left", fill="both", expand=True)
        dsb.pack(side="left", fill="y")
        self.details.tag_configure("title", font=self.title_font, spacing3=4)
        self.details.tag_configure("label", foreground=theme.MUTED)
        self.details.tag_configure("section", foreground=theme.MUTED, font=theme.FONTS["section"],
                                   spacing1=px(10), spacing3=px(4))
        self.details.tag_configure("chip", background="#eef1f5", foreground=theme.TEXT)
        self.details.tag_configure("notes", lmargin1=0, lmargin2=0)

    def _build_empty(self, parent):
        px = self._px
        e = ttk.Frame(parent, style="Surface.TFrame", padding=(px(22), px(28)))
        e.grid(row=0, column=0, sticky="nsew")
        e.columnconfigure((0, 1), weight=1, uniform="s")
        ttk.Label(e, text="Select a document", style="Title.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        hint = ttk.Label(e, text="Click a row to preview it here. Double-click or press Enter to open the file.",
                         style="SurfaceMuted.TLabel", justify="left", wraplength=px(300))
        e.bind("<Configure>", lambda ev: hint.configure(wraplength=max(ev.width - px(50), 150)))
        hint.grid(row=1, column=0, columnspan=2, sticky="w",
                                                                    pady=(px(6), px(16)))
        self.stat_docs = tk.StringVar(value="0")
        self.stat_inbox = tk.StringVar(value="0")
        for col, var, text in ((0, self.stat_docs, "documents"), (1, self.stat_inbox, "scans waiting")):
            box = ttk.Frame(e, style="Stat.TFrame", padding=(px(12), px(10)))
            box.grid(row=2, column=col, sticky="ew", padx=(0 if col == 0 else px(5), px(5) if col == 0 else 0))
            ttk.Label(box, textvariable=var, style="Big.TLabel").pack(anchor="w")
            ttk.Label(box, text=text, style="StatMuted.TLabel").pack(anchor="w")
        self.inbox_nudge = ttk.Button(e, text="File the waiting scans now", command=self.open_pending)
        self.inbox_nudge.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(px(16), 0))
        self.empty_frame = e

    def _set_sashes(self):
        """Start with a roomy results table: sidebar 236 px, details 410 px, the rest for results."""
        try:
            self.root.update_idletasks()
            total = self.body.winfo_width()
            if total > 700:
                self.body.sashpos(0, self._px(236))
                self.body.sashpos(1, total - self._px(410))
        except tk.TclError:
            pass

    def _bind_keys(self):
        self.root.bind("<Control-n>", lambda e: self.add_document())
        self.root.bind("<Control-f>", lambda e: (self.search_entry.focus_set(), self.search_entry.select_range(0, "end")))
        self.root.bind("<Control-e>", lambda e: self.edit_document())
        self.root.bind("<F5>", lambda e: self.refresh_all())
        self.search_entry.bind("<Escape>", lambda e: self.search_var.set(""))

    def _set_buttons(self, enabled):
        state = "normal" if enabled else "disabled"
        for b in (self.open_btn, self.edit_btn, self.more_btn):
            b.configure(state=state)
        if enabled:
            self.empty_frame.grid_remove()
            self.detail_frame.grid()
        else:
            self.detail_frame.grid_remove()
            self.empty_frame.grid()

    # ------------------------------------------------------------ data refresh
    def refresh_all(self, select=None):
        types = self.archive.list_types()
        self._type_ids = {t["name"]: t["id"] for t in types}
        names = [ALL_TYPES] + [t["name"] for t in types]
        self.type_cb.configure(values=names)
        if self.type_var.get() not in names:
            self.type_var.set(ALL_TYPES)
        self._type_rows = [t for t in types if t["doc_count"] > 0]
        self.type_list.delete(0, "end")
        for t in self._type_rows:
            self.type_list.insert("end", f"{t['name']} ({t['doc_count']})")
        self.type_list.configure(height=max(1, min(len(self._type_rows), 8)))
        try:
            n_bin = len(self.archive.list_deleted())
        except Exception:
            n_bin = 0
        self.nav_btns["bin"].configure(text=f"Recycle Bin ({n_bin})" if n_bin else "Recycle Bin")
        self._refresh_tags()
        self.refresh(select=select)

    def _schedule_refresh(self):
        if self._after_id:
            self.root.after_cancel(self._after_id)
        self._after_id = self.root.after(250, self.refresh)

    def refresh(self, select=None):
        self._after_id = None
        type_id = self._type_ids.get(self.type_var.get())
        try:
            res = self.archive.search(
                query=self.search_var.get(), type_id=type_id, tags=sorted(self.sel_tags),
                sort=SORTS.get(self.sort_var.get(), "added_desc"), limit=500)
        except Exception as e:
            log.exception("search failed")
            self.status.set(f"Search error: {e}")
            return
        keep = select if select is not None else self._current_id
        self.tree.delete(*self.tree.get_children())
        review = self.archive.REVIEW_TAG.casefold()
        for r in res["results"]:
            tags = ("needs",) if any(t.casefold() == review for t in r["tags"]) else ()
            self.tree.insert("", "end", iid=str(r["id"]), image=self._thumb_imgs.get(r["id"], ""), tags=tags, values=(
                r["name"], r["type_name"] or "", r["ref"], r["doc_date"] or "",
                ", ".join(r["tags"]), "Yes" if r["is_confidential"] else ""))
        self._queue_thumbs([r["id"] for r in res["results"]])
        shown, total = len(res["results"]), res["total"]
        filtering = bool(self.search_var.get().strip() or type_id or self.sel_tags)
        if not filtering:
            self._total_docs = total
        self.stat_docs.set(str(self._total_docs))
        count = f"{shown} of {total} shown" if shown < total else f"{total} document" + ("" if total == 1 else "s")
        self.count_var.set(count)
        self.status.set(f"{self._total_docs} documents in the archive")
        self.heading_var.set(self.type_var.get() if type_id else
                             ("Needs details" if self.sel_tags == {self.archive.REVIEW_TAG} else
                              ("Search results" if filtering else "All documents")))
        if total == 0:
            self.empty_lbl.place(relx=0.5, rely=0.4, anchor="center")
        else:
            self.empty_lbl.place_forget()
        self._refresh_chips(type_id)
        self._refresh_nav(filtering)
        if keep is not None and self.tree.exists(str(keep)):
            self.tree.selection_set(str(keep))
            self.tree.focus(str(keep))
            self.tree.see(str(keep))
        else:
            self._current_id = None
            self._show_details(None)

    def _refresh_chips(self, type_id):
        for w in self.chips.winfo_children():
            w.destroy()
        chips = []
        q = self.search_var.get().strip()
        if q:
            chips.append((f"Search: “{q}”  ✕", lambda: self.search_var.set("")))
        if type_id:
            chips.append((f"Type: {self.type_var.get()}  ✕", self._clear_type))
        for t in sorted(self.sel_tags, key=str.casefold):
            chips.append((f"Tag: {t}  ✕", lambda t=t: self._remove_tag(t)))
        if not chips:
            self.chips.pack_forget()
            return
        for text, cmd in chips:
            ttk.Button(self.chips, text=text, style="Chip.TButton", command=cmd).pack(side="left", padx=(0, self._px(6)))
        ttk.Button(self.chips, text="Clear all", style="Link.TButton", command=self.clear_filters).pack(side="left")
        if not self.chips.winfo_ismapped():
            self.chips.pack(fill="x", pady=(0, self._px(10)), after=self.chips_anchor)

    def _refresh_nav(self, filtering):
        needs_on = self.archive.REVIEW_TAG in self.sel_tags
        self.nav_btns["all"].configure(style="Nav.TButton" if filtering else "NavActive.TButton")
        self.nav_btns["needs"].configure(style="NavActive.TButton" if needs_on else "Nav.TButton")
        cur = self._type_ids.get(self.type_var.get())
        self.type_list.selection_clear(0, "end")
        for i, t in enumerate(self._type_rows):
            if t["id"] == cur:
                self.type_list.selection_set(i)

    def _on_type_pick(self, ev=None):
        sel = self.type_list.curselection()
        if not sel or sel[0] >= len(self._type_rows):
            return
        name = self._type_rows[sel[0]]["name"]
        self.type_var.set(ALL_TYPES if self.type_var.get() == name else name)     # click again to clear
        self.refresh()

    def _clear_type(self):
        self.type_var.set(ALL_TYPES)
        self.refresh()

    def _remove_tag(self, name):
        self.sel_tags.discard(name)
        self._refresh_tags()
        self.refresh()

    def toggle_needs_details(self):
        tag = self.archive.REVIEW_TAG
        if tag in self.sel_tags:
            self.sel_tags.discard(tag)
        else:
            self.sel_tags.add(tag)
        self._refresh_tags()
        self.refresh()

    def deselect(self):
        self.tree.selection_remove(self.tree.selection())
        self._current_id = None
        self._show_details(None)

    def _refresh_status_extras(self, ocr=True):
        """OCR progress, browser view and last backup in the status bar."""
        try:
            if not ocr:
                raise LookupError                        # keep the OCR text as it is

            st = self.archive.ocr_status()
            read = st["done"] + st["empty"]
            self.ocr_status_var.set(f"Text search: {read} of {read + st['pending'] + st['failed']} scans indexed"
                                    if st["available"] else "Text search: Tesseract not found")
        except LookupError:
            pass
        except Exception:
            log.exception("ocr status failed")
            self.ocr_status_var.set("")
        try:
            import webserver
            urls = webserver.manager.urls()
            self.web_status_var.set("● Browser view on · " + urls[0].rstrip("/") if urls
                                    else "Browser view off")
        except Exception:
            self.web_status_var.set("")
        try:
            days = self.archive.backup_status()["days_ago"]
            self.backup_status_var.set("No backup yet" if days is None else
                                       "Last backup: today" if days == 0 else
                                       f"Last backup: {days} day{'s' if days != 1 else ''} ago")
        except Exception:
            self.backup_status_var.set("")

    # ------------------------------------------------------------ thumbnails
    def _apply_thumb_mode(self):
        on = self.show_thumbs.get()
        ttk.Style(self.root).configure("Results.Treeview", rowheight=self._thumb_px + 8 if on else self._row_h)
        self.tree.configure(show="tree headings" if on else "headings")
        self.tree.heading("#0", text="")
        col_w = self._thumb_px + 20 + int(14 * self._thumb_px / 44)    # 20 px tree indent + picture + margin
        self.tree.column("#0", width=col_w, minwidth=col_w, stretch=False, anchor="center")

    def toggle_thumbnails(self):
        self.archive.set_setting("show_thumbnails", "1" if self.show_thumbs.get() else "0")
        self._apply_thumb_mode()
        self.refresh()

    def _queue_thumbs(self, ids):
        """Fill in thumbnails a few at a time so the list appears at once and stays responsive."""
        self._thumb_todo = [i for i in ids if i not in self._thumb_imgs] if self.show_thumbs.get() else []
        if self._thumb_todo and self._thumb_job is None:
            self._thumb_job = self.root.after(20, self._thumb_tick)

    def _thumb_tick(self):
        self._thumb_job = None
        start = time.monotonic()
        while self._thumb_todo and time.monotonic() - start < 0.05:
            doc_id = self._thumb_todo.pop(0)
            if not self.tree.exists(str(doc_id)):
                continue
            try:
                path = self.archive.thumbnail_for_document(doc_id, self._thumb_px)
                if path is None:
                    continue
                img = tk.PhotoImage(file=str(path))
            except Exception:
                log.exception("thumbnail failed")
                continue
            self._thumb_imgs[doc_id] = img
            self.tree.item(str(doc_id), image=img)
        if self._thumb_todo:
            self._thumb_job = self.root.after(15, self._thumb_tick)

    def export_results(self):
        """Save the documents matching the current search and filters to .xlsx or .csv."""
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Export results", defaultextension=".xlsx", initialfile="documents",
            filetypes=[("Excel workbook", "*.xlsx"), ("CSV (opens in Excel)", "*.csv")])
        if not path:
            return
        try:
            n = self.archive.export_file(
                path, query=self.search_var.get(), type_id=self._type_ids.get(self.type_var.get()),
                tags=sorted(self.sel_tags), sort=SORTS.get(self.sort_var.get(), "added_desc"))
        except Exception as e:
            log.exception("export failed")
            messagebox.showerror("Export failed", str(e), parent=self.root)
            return
        self.status.set(f"Exported {n} document(s) to {Path(path).name}")

    def _refresh_tags(self):
        needle = self.tag_filter_var.get().strip().casefold()
        all_tags = self.archive.list_tags()
        self.sel_tags &= {t["name"] for t in all_tags}          # tags renamed or deleted elsewhere
        tags = [t for t in all_tags if t["uses"] > 0 or t["name"] in self.sel_tags]
        self._tag_names = []
        self.tag_list.delete(0, "end")
        for t in tags:
            if needle and needle not in t["name"].casefold():
                continue
            self._tag_names.append(t["name"])
            self.tag_list.insert("end", f"{t['name']} ({t['uses']})")
            if t["name"] in self.sel_tags:
                self.tag_list.selection_set("end")

    def _on_tag_select(self, ev=None):
        picked = set(self.tag_list.curselection())
        for i, name in enumerate(self._tag_names):
            if i in picked:
                self.sel_tags.add(name)
            else:
                self.sel_tags.discard(name)
        self.refresh()

    def clear_tags(self):
        self.sel_tags.clear()
        self._refresh_tags()
        self.refresh()

    def clear_filters(self):
        self.sel_tags.clear()
        self.tag_filter_var.set("")
        self.type_var.set(ALL_TYPES)
        self.search_var.set("")
        self._refresh_tags()
        self.refresh()

    # ------------------------------------------------------------ selection / details
    def _on_select(self, ev=None):
        sel = self.tree.selection()
        self._current_id = int(sel[0]) if sel else None
        self._show_details(self._current_id)

    def _show_details(self, doc_id):
        t = self.details
        t.configure(state="normal")
        t.delete("1.0", "end")
        self.file_list.grid_remove()
        self._current_files = []
        doc = self.archive.get_document(doc_id) if doc_id is not None else None
        if not doc:
            t.configure(state="disabled")
            self._set_buttons(False)
            self.preview.clear()
            return

        def row(label, value):
            if value not in (None, ""):
                t.insert("end", f"{label}\t", "label")
                t.insert("end", f"{value}\n")

        # header: title, badges
        self.title_var.set(doc["name"])
        review = self.archive.REVIEW_TAG.casefold()
        for b in (self.type_badge, self.conf_badge, self.needs_badge):
            b.pack_forget()
        self.type_badge.configure(text=doc["type_name"] or "No type")
        self.type_badge.pack(side="left", padx=(0, self._px(6)))
        if doc["is_confidential"]:
            self.conf_badge.pack(side="left", padx=(0, self._px(6)))
        if any(tg.casefold() == review for tg in doc["tags"]):
            self.needs_badge.pack(side="left")

        # facts, then tags as clickable chips, then notes
        row("Document date", doc["doc_date"] or "—")
        for f in doc["fields"]:
            row(f["label"], format_value(f["data_type"], f["value"]))
        n_files = len(doc["files"])
        row("Files", f"{n_files} file{'s' if n_files != 1 else ''}")
        row("Added", doc["date_added"].replace("T", " ")[:16])
        if doc["tags"]:
            t.insert("end", "TAGS\n", "section")
            for i, tg in enumerate(doc["tags"]):
                name = f"tag{i}"
                t.tag_configure(name, underline=False)
                t.tag_bind(name, "<Button-1>", lambda e, tg=tg: self._add_tag_filter(tg))
                t.tag_bind(name, "<Enter>", lambda e: t.configure(cursor="hand2"))
                t.tag_bind(name, "<Leave>", lambda e: t.configure(cursor="arrow"))
                t.insert("end", f"  {tg}  ", ("chip", name))
                t.insert("end", "  ")
            t.insert("end", "\n")
        if doc["notes"]:
            t.insert("end", "NOTES\n", "section")
            t.insert("end", doc["notes"] + "\n", "notes")
        t.configure(state="disabled")

        self._current_files = [Path(f["abs_path"]) for f in doc["files"]]
        if len(self._current_files) > 1:
            self.file_list.delete(0, "end")
            for i, f in enumerate(doc["files"], start=1):
                self.file_list.insert("end", f"{i}. {f['original_filename']}")
            self.file_list.selection_set(0)
            self.file_list.grid()
        if self._current_files:
            self.preview.show(self._current_files[0])
        else:
            self.preview.clear("No file attached")
        self._set_buttons(True)

    def _show_more_menu(self):
        b = self.more_btn
        self.more_menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def _add_tag_filter(self, name):
        if name not in self.sel_tags:
            self.sel_tags.add(name)
            self._refresh_tags()
            self.refresh()

    def _on_file_pick(self, ev=None):
        sel = self.file_list.curselection()
        if sel and sel[0] < len(self._current_files):
            self.preview.show(self._current_files[sel[0]])

    def _selected_file(self):
        if not self._current_files:
            return None
        sel = self.file_list.curselection() if self.file_list.winfo_ismapped() else ()
        return self._current_files[sel[0] if sel else 0]

    # ------------------------------------------------------------ actions
    def open_file(self):
        path = self._selected_file()
        if path is None:
            return
        if not path.exists():
            messagebox.showerror("File missing", f"The file could not be found:\n{path}", parent=self.root)
            return
        try:
            open_with_default_app(path)
        except Exception as e:
            messagebox.showerror("Cannot open file", str(e), parent=self.root)

    def show_in_folder(self):
        path = self._selected_file()
        if path is None:
            return
        try:
            if sys.platform.startswith("win"):
                subprocess.Popen(["explorer", "/select,", str(path)])
            else:
                open_with_default_app(path.parent)
        except Exception as e:
            messagebox.showerror("Cannot open folder", str(e), parent=self.root)

    def add_document(self, prefill=None):
        while True:
            paths = filedialog.askopenfilenames(parent=self.root, title="Select scanned file(s)",
                                                filetypes=FILE_TYPES)
            if not paths:
                return
            dlg = DocumentDialog(self.root, self.archive, files=paths, prefill=prefill)
            self.root.wait_window(dlg)
            if not dlg.result:
                return
            self.refresh_all(select=dlg.result["doc_id"])
            prefill = dlg.result["prefill"]
            if not dlg.result["another"]:
                return

    def open_pending(self):
        win = self._pending_win
        try:
            if win is not None and win.winfo_exists():
                win.deiconify()
                win.lift()
                return
        except tk.TclError:
            pass
        self._pending_win = PendingWindow(self.root, self.archive, on_change=self._after_inbox_change)

    def _after_inbox_change(self, doc_id):
        if doc_id is not None:
            self.refresh_all(select=doc_id)
        self._poll_pending(reschedule=False)

    def _poll_pending(self, reschedule=True):
        """Show how many scans are waiting on the toolbar button (checked every 10 seconds)."""
        try:
            n = len(self.archive.pending_files()["files"])
            self._pending_n = n
            label = f"Scanner inbox ({n})" if n else "Scanner inbox"
            self.pending_btn.configure(text=label, style="Accent.TButton" if n else "TButton")
            self.nav_btns["inbox"].configure(text=label)
            self.stat_inbox.set(str(n))
            if n:
                self.inbox_nudge.configure(text=f"File the {n} waiting scan{'s' if n != 1 else ''} now")
                self.inbox_nudge.grid()
            else:
                self.inbox_nudge.grid_remove()
        except Exception:
            log.exception("inbox check failed")
        self._refresh_status_extras(ocr=False)
        if reschedule:
            self.root.after(10000, self._poll_pending)

    def import_folder(self):
        dlg = ImportDialog(self.root, self.archive)
        self.root.wait_window(dlg)
        if dlg.result and dlg.result["imported"]:
            self.refresh_all()
            self.status.set(f"Imported {len(dlg.result['imported'])} document(s). "
                            f"Tick the tag \u201c{self.archive.REVIEW_TAG}\u201d to fill in their details.")

    def edit_document(self):
        if self._current_id is None:
            return
        dlg = DocumentDialog(self.root, self.archive, doc_id=self._current_id)
        self.root.wait_window(dlg)
        if dlg.result:
            self.refresh_all(select=dlg.result["doc_id"])
            self._show_details(dlg.result["doc_id"])

    def delete_document(self):
        if self._current_id is None:
            return
        doc = self.archive.get_document(self._current_id)
        if not doc:
            return
        if not messagebox.askyesno(
                "Delete document", f"Move \u201c{doc['name']}\u201d to the Recycle Bin?\n"
                "You can restore it from File > Recycle Bin.", parent=self.root):
            return
        self.archive.delete_document(self._current_id)
        self._current_id = None
        self.refresh_all()
        self.status.set(f"Moved \u201c{doc['name']}\u201d to the Recycle Bin")

    def open_recycle_bin(self):
        RecycleBin(self.root, self.archive, on_change=self.refresh_all)

    def _update_title(self):
        office = (self.archive.get_setting("office_name", "") or "").strip()
        self.root.title(f"{office} - Document Archive" if office else "Office Document Archive")

    def _startup_checks(self):
        """Once a day at most: remind about backups that are overdue."""
        try:
            if not self.archive.backup_due():
                return
            today = date.today().isoformat()
            if self.archive.get_setting("backup_prompt_date") == today:
                return
            self.archive.set_setting("backup_prompt_date", today)
            st = self.archive.backup_status()
            days = st["days_ago"]
            self.show_banner("No backup has been made yet." if days is None
                             else f"The last backup was {days} day{'s' if days != 1 else ''} ago.")
        except Exception:
            log.exception("backup reminder failed")

    def backup_now(self):
        start_backup(self.root, self.archive)

    def index_scans(self):
        dlg = OcrDialog(self.root, self.archive)
        dlg.run()
        if dlg.changed:
            self.status.set("Scan text indexed. Searches now look inside the scans.")
        self._refresh_status_extras()

    def toggle_autostart(self):
        try:
            if self.autostart_var.get():
                winstartup.enable()
            else:
                winstartup.disable()
        except winstartup.StartupError as e:
            messagebox.showinfo("Start with Windows", str(e), parent=self.root)
        self.autostart_var.set(winstartup.is_enabled())          # always show what is really set

    def open_web_dialog(self):
        WebDialog(self.root, self.archive).run()
        self._refresh_status_extras(ocr=False)

    def open_settings(self):
        SettingsWindow(self.root, self.archive, on_change=self._update_title).run()

    def open_type_manager(self):
        TypeManager(self.root, self.archive, on_change=self.refresh_all).run()

    def open_tag_manager(self):
        TagManager(self.root, self.archive, on_change=self.refresh_all).run()

    def check_archive(self):
        CheckDialog(self.root, self.archive).run()

    def open_activity_log(self):
        ActivityLog(self.root, self.archive).run()

    def about(self):
        n_docs = self.archive.search(limit=1)["total"]
        messagebox.showinfo(
            "About", "Office Document Archive\n\n"
            f"Documents: {n_docs}\nDocument types: {len(self.archive.list_types())}\n"
            f"Database version: {db.schema_version(self.archive.conn)}\n\n"
            f"Data folder:\n{self.archive.data_dir}", parent=self.root)
