"""ui/add_dialog.py - the Add / Edit Document form.

DocumentForm holds the form and all its rules. It is used two ways:
  DocumentDialog - a modal window (Add Document, Edit Document)
  DocumentPanel  - embedded in another window (the Scanner inbox filing queue)
"""
import os
import subprocess
import sys
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import services
from services import ArchiveError, format_value, norm, suggest_from_list, validate_value
from ui import theme
from ui.preview import Preview
from ui.type_dialogs import FieldBuilderDialog, ask_new_type, _center
from ui.widgets import AutoSuggestEntry, TagInput

FILE_TYPES = [("Scans and documents", "*.pdf *.jpg *.jpeg *.png *.tif *.tiff *.bmp"),
              ("All files", "*.*")]
HINTS = {"date": "YYYY-MM-DD or MM/DD/YYYY", "year": "4 digits, e.g. 2026", "number": "Numbers only"}
CHECKED = ("date", "year", "number")
LABEL_W = 136                                   # label column width, the same in every section          # data types checked as soon as the field is left


def open_with_default_app(path):
    path = str(path)
    if sys.platform.startswith("win"):
        os.startfile(path)                                   # noqa: only exists on Windows
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def _text_box(parent, height):
    """A tk.Text that looks like a themed entry (border turns navy on focus)."""
    return tk.Text(parent, height=height, wrap="word", relief="flat", borderwidth=0, padx=8, pady=6,
                   highlightthickness=1, highlightbackground=theme.BORDER_STRONG, highlightcolor=theme.ACCENT,
                   bg=theme.SURFACE, font=theme.FONTS.get("base"))


class DocumentForm:
    """Mixin with the whole form. The class that uses it must be a Tk widget and provide
    _regrab() and _finish(result). Call _init_form() then _build_form(container)."""

    # ------------------------------------------------------------ set-up
    def _init_form(self, archive, files=None, doc_id=None):
        self.archive = archive
        self.doc_id = doc_id
        self.files = [Path(f) for f in (files or [])]      # add mode: files to file
        self.new_files = []                                  # edit mode: extra files to attach
        self.result = None
        self.type_id = None
        self._type_name = ""
        self._busy = False
        self._fields = []
        self._widgets = {}
        self._auto_name = ""
        self._doc = None
        self._display_files = []
        self._msgs = {}                                      # key -> (message label, hint text)
        self._errors = {}                                    # key -> error text

    def _build_form(self, container, buttons=True):
        if not theme.FONTS:
            theme.apply(self.winfo_toplevel())
        root = ttk.Frame(container)
        root.pack(fill="both", expand=True)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)
        self.form_root = root

        # ---- left: the scan, large
        left = ttk.Frame(root, padding=(12, 12, 12, 12))
        left.grid(row=0, column=0, sticky="nsew")
        self.preview = Preview(left, width=380, height=470)
        self.preview.pack(fill="both", expand=True)
        self.file_list = tk.Listbox(left, height=3, exportselection=False)
        self.file_list.pack(fill="x", pady=(8, 6))
        self.file_list.bind("<<ListboxSelect>>", self._on_file_select)
        self.file_list.bind("<Double-1>", self._open_selected_file)
        row = ttk.Frame(left)
        row.pack(fill="x")
        ttk.Button(row, text="Add files...", command=self._add_files).pack(side="left")
        self.remove_btn = ttk.Button(row, text="Remove", command=self._remove_file)
        self.remove_btn.pack(side="left", padx=6)

        # ---- right: the form, in three sections
        card = ttk.Frame(root, style="Surface.TFrame", padding=(22, 16, 22, 14))
        card.grid(row=0, column=1, sticky="nsew")
        card.columnconfigure(1, weight=1)
        card.columnconfigure(0, minsize=LABEL_W)
        self.form_card = card
        r = self._section(card, 0, "BASICS", top=0)

        self.type_entry = AutoSuggestEntry(
            card, self.archive.suggest_types, on_select=lambda t: self._commit_type(),
            on_commit=lambda t: self._commit_type(), show_button=True, max_rows=10, style="Surface.TFrame")
        self.type_entry.entry.bind("<FocusOut>", lambda e: self._commit_type(), add="+")
        r = self._field(card, r, "Document type", self.type_entry, self.type_entry.entry,
                        "Pick an existing type, or type a new one to create it.", key="type")

        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(card, textvariable=self.name_var)
        r = self._field(card, r, "Name", name_entry, name_entry,
                        "Filled in from the type details. Leave blank to use the file name.", key="name")

        self.date_var = tk.StringVar()
        drow = ttk.Frame(card, style="Surface.TFrame")
        self.date_entry = ttk.Entry(drow, textvariable=self.date_var, width=18)
        self.date_entry.pack(side="left")
        ttk.Button(drow, text="Today", style="SurfaceLink.TButton", takefocus=0,
                   command=lambda: (self.date_var.set(date.today().isoformat()), self._check("date"))
                   ).pack(side="left", padx=(6, 0))
        r = self._field(card, r, "Document date", drow, self.date_entry, HINTS["date"], key="date", fill=False)
        self.date_entry.bind("<FocusOut>", lambda e: self._check("date"), add="+")

        self.details_head = ttk.Label(card, text="DETAILS", style="SurfaceSection.TLabel")
        self.details_head.grid(row=r, column=0, columnspan=2, sticky="w", pady=(18, 6))
        self.fields_frame = ttk.Frame(card, style="Surface.TFrame")
        self.fields_frame.grid(row=r + 1, column=0, columnspan=2, sticky="ew")
        self.fields_frame.columnconfigure(1, weight=1)
        self.fields_frame.columnconfigure(0, minsize=LABEL_W)
        self.details_head.grid_remove()
        self.fields_frame.grid_remove()
        r += 2

        r = self._section(card, r, "TAGS AND NOTES")
        self.tags = TagInput(card, self.archive.suggest_tags, style="Surface.TFrame")
        r = self._field(card, r, "Tags", self.tags, self.tags.entry.entry,
                        "Type a tag and press Enter or a comma. Pick a suggestion with the arrow keys.",
                        key="tags", sticky="nw")
        self.notes = _text_box(card, 4)
        r = self._field(card, r, "Notes", self.notes, self.notes, "", key="notes", sticky="nw")
        self.conf_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(card, text="Confidential: hide from people using the browser view",
                        variable=self.conf_var, style="Surface.TCheckbutton").grid(
            row=r, column=1, sticky="w", pady=(4, 0))
        r += 1
        card.rowconfigure(r, weight=1)
        self.footer = ttk.Frame(card, style="Surface.TFrame")
        self.footer.grid(row=r + 1, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        if buttons:
            ttk.Button(self.footer, text="Cancel", command=self._cancel).pack(side="right")
            ttk.Button(self.footer, text="Save", style="Accent.TButton",
                       command=lambda: self._save(False)).pack(side="right", padx=8)
            if not self.doc_id:
                ttk.Button(self.footer, text="Save and add another",
                           command=lambda: self._save(True)).pack(side="right")

    def _section(self, parent, row, text, top=18):
        ttk.Label(parent, text=text, style="SurfaceSection.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(top, 6))
        return row + 1

    def _field(self, parent, row, label, widget, focus_widget, hint, key, sticky="w", fill=True):
        """Label + widget on one row, a hint/error line under it. Returns the next free row."""
        ttk.Label(parent, text=label, style="Surface.TLabel").grid(
            row=row, column=0, sticky=sticky, padx=(0, 14), pady=(4, 0))
        widget.grid(row=row, column=1, sticky="ew" if fill else "w", pady=(4, 0))
        msg = ttk.Label(parent, text="", style="FormHint.TLabel", wraplength=460, justify="left")
        msg.grid(row=row + 1, column=1, sticky="w", pady=(2, 2))
        msg.grid_remove()
        self._msgs[key] = (msg, hint)
        if hint:
            focus_widget.bind("<FocusIn>", lambda e, k=key: self._show_hint(k, True), add="+")
            focus_widget.bind("<FocusOut>", lambda e, k=key: self._show_hint(k, False), add="+")
        return row + 2

    def _show_hint(self, key, on):
        msg, hint = self._msgs[key]
        if key in self._errors:
            return
        if on and hint:
            msg.configure(text=hint, style="FormHint.TLabel")
            msg.grid()
        else:
            msg.grid_remove()

    def _set_error(self, key, text):
        msg, hint = self._msgs[key]
        if text:
            self._errors[key] = text
            msg.configure(text=text, style="FormError.TLabel")
            msg.grid()
        else:
            self._errors.pop(key, None)
            msg.grid_remove()

    def _check(self, key):
        """Check one date/number/year field now. Returns True if it is fine."""
        if key == "date":
            value, dtype, label = self.date_var.get(), "date", "Document date"
        else:
            f = next((f for f in self._fields if f["id"] == key), None)
            if f is None or key not in self._widgets:
                return True
            value, dtype, label = self._widgets[key]["get"](), f["data_type"], f["label"]
        try:
            validate_value(dtype, value)
        except ValueError as e:
            text = str(e).rstrip(".")
            self._set_error(key, f"{label} {text}." if text.startswith("must") else f"{label}: {text}.")
            return False
        self._set_error(key, "")
        return True

    # ------------------------------------------------------------ helpers
    def _field_options(self, field_id):
        for f in self._fields:
            if f["id"] == field_id:
                return f["options"]
        return []

    def is_dirty(self):
        """True when the user has typed anything worth keeping (used before switching scans)."""
        if self.name_var.get().strip() and self.name_var.get().strip() != self._auto_name:
            return True
        if self.date_var.get().strip() or self.tags.get_tags() or self.tags.entry.get().strip():
            return True
        return bool(self.notes.get("1.0", "end").strip())

    # ------------------------------------------------------------ files
    def _all_files(self):
        if self.doc_id:
            return [Path(f["abs_path"]) for f in self._doc["files"]] + self.new_files
        return self.files

    def _refresh_files(self, select=0):
        files = self._all_files()
        self._display_files = files
        self.file_list.delete(0, "end")
        for i, p in enumerate(files, start=1):
            self.file_list.insert("end", f"{i}. {p.name}")
        self.file_list.configure(height=max(1, min(len(files), 4)))
        if files:
            idx = min(select, len(files) - 1)
            self.file_list.selection_set(idx)
            self.preview.show(files[idx])
        else:
            self.preview.clear("No file selected")
        self.remove_btn.configure(state="normal" if self._removable() else "disabled")

    def _removable(self):
        if self.doc_id:
            return bool(self.new_files)
        return len(self.files) > 1

    def _on_file_select(self, ev=None):
        sel = self.file_list.curselection()
        if sel and sel[0] < len(self._display_files):
            self.preview.show(self._display_files[sel[0]])

    def _open_selected_file(self, ev=None):
        sel = self.file_list.curselection()
        if sel:
            try:
                open_with_default_app(self._display_files[sel[0]])
            except Exception as e:
                messagebox.showerror("Cannot open file", str(e), parent=self)

    def _add_files(self):
        paths = filedialog.askopenfilenames(parent=self, title="Add scanned files", filetypes=FILE_TYPES)
        self._regrab()
        if not paths:
            return
        target = self.new_files if self.doc_id else self.files
        for p in paths:
            if Path(p) not in target:
                target.append(Path(p))
        self._refresh_files(select=len(self._all_files()) - 1)

    def _remove_file(self):
        sel = self.file_list.curselection()
        if not sel:
            return
        idx = sel[0]
        if self.doc_id:
            existing = len(self._doc["files"])
            if idx < existing:
                messagebox.showinfo("Cannot remove", "Files already in the archive cannot be removed here.", parent=self)
                self._regrab()
                return
            del self.new_files[idx - existing]
        elif len(self.files) > 1:
            del self.files[idx]
        self._refresh_files(select=max(idx - 1, 0))

    # ------------------------------------------------------------ type handling
    def _commit_type(self):
        if self._busy:
            return
        text = norm(self.type_entry.get())
        if text.casefold() == self._type_name.casefold():
            return
        self._busy = True
        try:
            if not text:
                self._set_type(None)
                return
            tid = self.archive.find_type(text)
            if tid is None:
                tid = self._create_new_type(text)
                self._regrab()
                if tid is None:
                    self.type_entry.set(self._type_name)
                    return
            self._set_type(tid)
        finally:
            self._busy = False

    def _create_new_type(self, text):
        similar = [s for s in self.archive.similar_types(text) if s.casefold() != text.casefold()]
        choice = ask_new_type(self, text, similar)
        self._regrab()
        if choice is None:
            return None
        if choice[0] == "existing":
            return self.archive.find_type(choice[1])
        fields = FieldBuilderDialog(self, self.archive, text).show()
        self._regrab()
        if fields is None:
            return None
        try:
            return self.archive.create_type(text, fields)
        except (ValueError, ArchiveError) as e:
            messagebox.showerror("Cannot create type", str(e), parent=self)
            self._regrab()
            return None

    def _set_type(self, type_id):
        self.type_id = type_id
        for w in self.fields_frame.winfo_children():
            w.destroy()
        for key in [k for k in self._msgs if isinstance(k, int)]:
            self._msgs.pop(key)
            self._errors.pop(key, None)
        self._widgets = {}
        self._fields = []
        if type_id is None:
            self._type_name = ""
            self.type_entry.set("")
            self.details_head.grid_remove()
            self.fields_frame.grid_remove()
            self._update_auto_name()
            return
        t = self.archive.get_type(type_id)
        self._type_name = t["name"]
        self.type_entry.set(t["name"])
        self._fields = t["fields"]
        self.details_head.configure(text=f"{t['name'].upper()} DETAILS")
        if not self._fields:
            ttk.Label(self.fields_frame, text="This type has no extra details.",
                      style="SurfaceMuted.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        for i, f in enumerate(self._fields):
            self._add_field_row(i, f)
        self.details_head.grid()
        self.fields_frame.grid()
        self._update_auto_name()

    # ------------------------------------------------------------ type fields
    def _add_field_row(self, i, f):
        frame = self.fields_frame
        row = i * 2
        label = f["label"] + (" *" if f["is_required"] else "")
        dt = f["data_type"]
        if dt == "dropdown":
            ent = AutoSuggestEntry(
                frame, lambda text, f=f: suggest_from_list(self._field_options(f["id"]), text, 12),
                on_select=lambda t, f=f: self._commit_dropdown(f),
                on_commit=lambda t, f=f: self._commit_dropdown(f), show_button=True, max_rows=10,
                style="Surface.TFrame")
            ent.entry.bind("<FocusOut>", lambda e, f=f: self._commit_dropdown(f), add="+")
            ent.var.trace_add("write", lambda *a: self._update_auto_name())
            self._field(frame, row, label, ent, ent.entry, "Pick from the list, or type a new choice.", key=f["id"])
            self._widgets[f["id"]] = {"get": ent.get, "set": ent.set, "kind": "dropdown"}
        elif dt == "yesno":
            var = tk.StringVar()
            cb = ttk.Combobox(frame, textvariable=var, values=["", "Yes", "No"], state="readonly", width=10)
            self._field(frame, row, label, cb, cb, "", key=f["id"], fill=False)
            self._widgets[f["id"]] = {"get": var.get, "set": var.set, "kind": "yesno"}
        elif dt == "longtext":
            txt = _text_box(frame, 3)
            self._field(frame, row, label, txt, txt, "", key=f["id"], sticky="nw")

            def put(value, txt=txt):
                txt.delete("1.0", "end")
                txt.insert("1.0", value)
            self._widgets[f["id"]] = {"get": lambda txt=txt: txt.get("1.0", "end").strip(),
                                      "set": put, "kind": "longtext"}
        else:
            var = tk.StringVar()
            ent = ttk.Entry(frame, textvariable=var)
            self._field(frame, row, label, ent, ent, HINTS.get(dt, ""), key=f["id"])
            var.trace_add("write", lambda *a: self._update_auto_name())
            if dt in CHECKED:
                ent.bind("<FocusOut>", lambda e, k=f["id"]: self._check(k), add="+")
            self._widgets[f["id"]] = {"get": var.get, "set": var.set, "kind": dt}

    def _commit_dropdown(self, f):
        if self._busy:
            return
        w = self._widgets.get(f["id"])
        if not w:
            return
        text = norm(w["get"]())
        if not text:
            return
        for opt in f["options"]:
            if opt.casefold() == text.casefold():
                if opt != w["get"]():
                    w["set"](opt)
                return
        self._busy = True
        try:
            if messagebox.askyesno("New choice", f"“{text}” is not in the list for {f['label']}.\n"
                                   "Add it as a new choice?", parent=self):
                opt = self.archive.add_field_option(f["id"], text)
                f["options"].append(opt)
                w["set"](opt)
            else:
                w["set"]("")
        finally:
            self._busy = False
            self._regrab()

    def _update_auto_name(self):
        if not self.type_id:
            return
        current = self.name_var.get().strip()
        if self.doc_id and current:
            return
        parts = []
        for f in self._fields:
            if f["is_key"] and f["id"] in self._widgets:
                v = self._widgets[f["id"]]["get"]().strip()
                if v:
                    parts.append(v)
        suggestion = " ".join([self._type_name] + parts) if parts else ""
        if current == "" or current == self._auto_name:
            self.name_var.set(suggestion)
            self._auto_name = suggestion

    def _set_field_value(self, f, value):
        w = self._widgets.get(f["id"])
        if w is not None and value is not None:
            w["set"](format_value(f["data_type"], value))

    # ------------------------------------------------------------ load / prefill
    def _load_document(self):
        doc = self.archive.get_document(self.doc_id)
        self._doc = doc
        self._set_type(doc["type_id"])
        self._type_name = doc["type_name"] or ""
        self.name_var.set(doc["name"])
        self._auto_name = ""
        self.date_var.set(doc["doc_date"] or "")
        for f in self._fields:
            self._set_field_value(f, doc["details"].get(str(f["id"])))
        self.tags.set_tags(doc["tags"])
        self.notes.insert("1.0", doc["notes"])
        self.conf_var.set(doc["is_confidential"])

    def _apply_prefill(self, p):
        if p.get("type_id"):
            self._set_type(p["type_id"])
            for f in self._fields:
                self._set_field_value(f, p.get("details", {}).get(f["id"]))
            self._update_auto_name()

    def _make_prefill(self, details):
        keep = {fid: v for fid, v in details.items()
                if next(f for f in self._fields if f["id"] == fid)["data_type"] != "id"}
        return {"type_id": self.type_id, "details": keep}

    # ------------------------------------------------------------ save
    def _collect_details(self):
        out = {}
        for f in self._fields:
            w = self._widgets[f["id"]]
            if w["kind"] == "dropdown":
                self._commit_dropdown(f)
            val = w["get"]().strip()
            if val:
                out[f["id"]] = val
        return out

    def _ref_text(self, details):
        return " | ".join(str(details[f["id"]]) for f in self._fields if f["is_key"] and f["id"] in details)

    def _confirm(self, title, message):
        ok = messagebox.askyesno(title, message, parent=self, icon="warning")
        self._regrab()
        return ok

    def _check_all(self):
        """Check date/number/year fields; show each problem under its field. True if all are fine."""
        keys = ["date"] + [f["id"] for f in self._fields if f["data_type"] in CHECKED]
        bad = [k for k in keys if not self._check(k)]
        return not bad

    def _save(self, another):
        if self._busy:
            return
        self._commit_type()
        if not self._check_all():
            return
        details = self._collect_details()
        name = norm(self.name_var.get())
        doc_date = self.date_var.get().strip() or None
        tags = self.tags.get_tags()
        pending = self.tags.entry.get().strip()
        if pending:
            tags.append(pending)
        notes = self.notes.get("1.0", "end").strip()
        confidential = self.conf_var.get()
        try:
            if self.doc_id is None and not self.files:
                raise ValueError("Select at least one file.")
            new_files = self.files if self.doc_id is None else self.new_files
            allow = False
            dups = self.archive.check_duplicate_files(new_files) if new_files else {}
            if dups:
                lines = []
                for path, matches in dups.items():
                    lines.append(f"• {Path(path).name}  is already filed as  “{matches[0]['name']}”"
                                 + (" (in the Recycle Bin)" if matches[0]["is_deleted"] else ""))
                if not self._confirm("File already in the archive",
                                     "\n".join(lines) + "\n\nFile it again anyway?"):
                    return
                allow = True
            if self.type_id:
                merged = dict(details)
                dup_docs = self.archive.find_key_duplicates(self.type_id, merged, exclude_id=self.doc_id)
                if dup_docs:
                    ref = self._ref_text(details)
                    if not self._confirm(
                            "Possible duplicate",
                            f"“{dup_docs[0]['name']}” already has the same {self._type_name} "
                            f"details ({ref}).\n\nSave this one anyway?"):
                        return
            if self.doc_id is None:
                doc_id = self.archive.add_document(
                    self.files, name=name, type_id=self.type_id, doc_date=doc_date, details=details,
                    tags=tags, notes=notes, confidential=confidential, allow_duplicate_files=allow)
            else:
                doc_id = self.doc_id
                full = dict(details)
                if self._doc and self.type_id == self._doc["type_id"]:
                    shown = {f["id"] for f in self._fields}
                    for k, v in self._doc["details"].items():
                        if int(k) not in shown:
                            full[int(k)] = v        # keep values of hidden fields
                self.archive.update_document(
                    doc_id, name=name, type_id=self.type_id, doc_date=doc_date, details=full,
                    tags=tags, notes=notes, confidential=confidential)
                if self.new_files:
                    self.archive.add_files(doc_id, self.new_files, allow_duplicate_files=allow)
        except ValueError as e:
            messagebox.showerror("Please check the form", str(e), parent=self)
            self._regrab()
            return
        except (ArchiveError, OSError) as e:
            messagebox.showerror("Could not save", str(e), parent=self)
            self._regrab()
            return
        self._finish({"doc_id": doc_id, "another": another,
                      "prefill": self._make_prefill(details) if another and self.type_id else None})


class DocumentDialog(tk.Toplevel, DocumentForm):
    """Add a document (files given) or edit one (doc_id given). Check .result after it closes:
    None if cancelled, else {"doc_id", "another", "prefill"}."""

    def __init__(self, parent, archive, files=None, doc_id=None, prefill=None):
        super().__init__(parent)
        self._init_form(archive, files, doc_id)
        self.title("Edit Document" if doc_id else "Add Document")
        self.transient(parent.winfo_toplevel())
        self.minsize(1040, 720)
        self.configure(bg=theme.BG)
        self._build_form(self)
        if doc_id:
            self._load_document()
        elif prefill:
            self._apply_prefill(prefill)
        self._refresh_files()
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Escape>", lambda e: self._cancel())
        _center(self, parent.winfo_toplevel())
        self.wait_visibility()
        self._regrab()
        self.type_entry.focus_entry()

    def _regrab(self):
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _finish(self, result):
        self.result = result
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()


class DocumentPanel(ttk.Frame, DocumentForm):
    """The form inside another window (Scanner inbox). Not modal. Buttons: Skip, Save, Save and next.
    on_saved(result) runs after a save (result as in DocumentDialog); on_skip() when Skip is pressed."""

    def __init__(self, parent, archive, files, prefill=None, on_saved=None, on_skip=None, has_next=True):
        super().__init__(parent)
        self._init_form(archive, files)
        self.on_saved = on_saved
        self.on_skip = on_skip
        self._build_form(self, buttons=False)
        ttk.Button(self.footer, text="Skip for now", command=self._skip).pack(side="left")
        self.keep_var = tk.BooleanVar(value=bool(prefill))
        self.save_btn = ttk.Button(self.footer, text="Save and next" if has_next else "Save",
                                   style="Accent.TButton", command=lambda: self._save(self.keep_var.get()))
        self.save_btn.pack(side="right")
        if has_next:
            ttk.Checkbutton(self.footer, text="Keep type and details for the next scan", variable=self.keep_var,
                            style="Surface.TCheckbutton").pack(side="right", padx=(0, 14))
        if prefill:
            self._apply_prefill(prefill)
        self._refresh_files()

    def _regrab(self):
        pass                                         # not modal: nothing to take back

    def _finish(self, result):
        self.result = result
        if self.on_saved:
            self.on_saved(result)

    def _cancel(self):
        self._skip()

    def _skip(self):
        if self.on_skip:
            self.on_skip()
