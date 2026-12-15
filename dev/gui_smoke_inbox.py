"""Headless GUI smoke test (Linux + Xvfb). Drives the real windows and saves screenshots.
Run:  xvfb-run -a -s "-screen 0 1400x900x24" python3 dev/gui_smoke_inbox.py
"""
import os, sys, tempfile, time, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageGrab
import services
from ui import theme
from ui.pending_window import PendingWindow
from ui.add_dialog import DocumentDialog

SH = Path(tempfile.mkdtemp(prefix="shots_")); tmp = Path(tempfile.mkdtemp()); print("screenshots in", SH)
def _grab_app():
    """Windows: render only this app's newest window with PrintWindow. Unlike a screen grab, this never
    captures other programs, even when they cover the test window."""
    import ctypes
    from ctypes import wintypes
    wins = [root] + [w for w in root.winfo_children() if isinstance(w, tk.Toplevel) and w.winfo_ismapped()]
    w = wins[-1]
    w.update_idletasks()
    u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32
    hwnd = int(w.wm_frame(), 16)
    r = wintypes.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    width, height = r.right - r.left, r.bottom - r.top
    hdc = u32.GetWindowDC(hwnd)
    mdc = g32.CreateCompatibleDC(hdc)
    bmp = g32.CreateCompatibleBitmap(hdc, width, height)
    g32.SelectObject(mdc, bmp)
    u32.PrintWindow(hwnd, mdc, 2)                      # 2 = PW_RENDERFULLCONTENT
    buf = ctypes.create_string_buffer(width * height * 4)
    bi = (ctypes.c_uint32 * 10)(40, width, (-height) & 0xFFFFFFFF, 1 | (32 << 16), 0, 0, 0, 0, 0, 0)
    g32.GetDIBits(mdc, bmp, 0, height, buf, bi, 0)
    g32.DeleteObject(bmp); g32.DeleteDC(mdc); u32.ReleaseDC(hwnd, hdc)
    return Image.frombuffer("RGB", (width, height), buf, "raw", "BGRX", 0, 1)
def shot(name):
    root.update_idletasks(); root.update(); time.sleep(0.2); root.update()
    (ImageGrab.grab(xdisplay=os.environ["DISPLAY"]) if "DISPLAY" in os.environ else _grab_app()).save(SH / f"{name}.png")
def ok(cond, msg): print(("PASS " if cond else "FAIL ") + msg)
def ok(cond, msg): print(("PASS " if cond else "FAIL ") + msg); results.append(bool(cond))
results = []

import fitz
arc = services.Archive(tmp/"data"); arc.ensure_seeded(HERE / "profile.json")
res = arc.find_type("Resolution")
watch = tmp / "scanner"; watch.mkdir()
old = time.time() - 600
for i, name in enumerate(["scan_a.pdf", "scan_b.pdf", "scan_c.pdf", "scan_d.pdf"]):
    d = fitz.open(); pg = d.new_page(); pg.insert_text((72, 72), f"SCAN {name}", fontsize=18); d.save(str(watch / name)); d.close()
    os.utime(watch / name, (old + i, old + i))          # older than the settle time, in a fixed order
arc.set_watch_folder(str(watch))

root = tk.Tk(); root.geometry("200x100+0+0"); theme.apply(root)
errors = []
root.report_callback_exception = lambda e, v, tb: errors.append("".join(traceback.format_exception(e, v, tb)))
answers = []                                             # next answers for askyesno; default Yes
messagebox.askyesno = lambda *a, **k: answers.pop(0) if answers else True
infos = []
messagebox.showinfo = lambda *a, **k: infos.append(a[:2])
changes = []

win = PendingWindow(root, arc, on_change=changes.append); win.geometry("1380x840+0+0"); root.update()
paths = [str(watch / n) for n in ("scan_a.pdf", "scan_b.pdf", "scan_c.pdf", "scan_d.pdf")]
ok(len(win.tree.get_children()) == 4, "4 scans listed")
ok(win.panel is not None and win._panel_paths == (paths[0],), f"first scan selected and its form shown {win._panel_paths}")
p = win.panel
ok(p.save_btn.cget("text") == "Save and next", "button says Save and next")
shot("u2_01_queue")

# inline check: a bad date is shown under the field and nothing is saved
p.type_entry.set("Resolution"); p._commit_type(); root.update()
fid = {f["label"]: f["id"] for f in p._fields}
p._widgets[fid["Ref No."]]["set"]("45"); p._widgets[fid["Source"]]["set"]("Sangguniang Bayan")
p.date_var.set("13/45/2026"); p.keep_var.set(True); p._save(p.keep_var.get()); root.update()
ok("date" in p._errors and p._msgs["date"][0].winfo_ismapped() and not changes, f"bad date shown inline, not saved: {p._errors}")
shot("u2_02_date_error")
p.date_var.set("2026-02-10"); p.tags.add_tag("council"); p._save(p.keep_var.get()); root.update()
ok(changes and isinstance(changes[-1], int), f"filed, on_change got doc id {changes}")
doc = arc.get_document(changes[-1])
ok(doc["name"] == "Resolution 45" and doc["doc_date"] == "2026-02-10" and doc["tags"] == ["council"], f"saved {doc['name']!r} {doc['doc_date']} {doc['tags']}")
ok(len(win.tree.get_children()) == 3 and win._panel_paths == (paths[1],), f"moved on to the next scan {win._panel_paths}")
p2 = win.panel
ok(p2 is not p and p2.type_id == res and p2.keep_var.get(), "next form keeps the type")
ok(p2._widgets[fid["Source"]]["get"]() == "Sangguniang Bayan", "and keeps the non-ID details")
ok(p2._widgets[fid["Ref No."]]["get"]() == "" or arc.get_type(res)["fields"][0]["data_type"] != "id", "but drops the reference no.")
shot("u2_03_next_prefilled")

# switching scans with unsaved typing asks first; answering No keeps the form
p2.notes.insert("1.0", "half typed")
answers.append(False)
win.tree.selection_set(win.tree.get_children()[1]); root.update()
ok(win.panel is p2 and win._panel_paths == (paths[1],), "No: stays on the scan, typing kept")
answers.append(True)
win.tree.selection_set(win.tree.get_children()[1]); root.update()
ok(win.panel is not p2 and win._panel_paths == (paths[2],), "Yes: switched to the other scan")

# skip moves on without filing
win.skip(); root.update()
ok(win._panel_paths == (paths[3],) and len(win.tree.get_children()) == 3, "Skip goes to the next scan, nothing filed")
ok(win.panel.save_btn.cget("text") == "Save and next", "last in the list but others left: Save and next")
win.skip(); root.update(); ok(infos and "last scan" in infos[-1][1], "Skip on the last scan says so")

# file two scans together as one document
ids = win.tree.get_children(); win.tree.selection_set(ids[1:3]); root.update()
ok(set(win._panel_paths) == {paths[2], paths[3]} and len(win.panel.files) == 2, "two scans selected: one form, two files")
win.panel.keep_var.set(False); win.panel.name_var.set("Two pages"); win.panel._save(False); root.update()
ok(len(arc.get_document(changes[-1])["files"]) == 2, "filed as one document with two files")
ok(win._panel_paths == (paths[1],) and win.panel.type_id is None, "back to the remaining scan, no type kept")

# file the last one: empty state
ok(win.panel.save_btn.cget("text") == "Save", "only one scan left: button says Save")
win.panel.name_var.set("Last"); win.panel._save(False); root.update()
ok(not win.tree.get_children() and win.panel is None and win.empty.winfo_ismapped()
   and win.empty_title.get() == "All caught up", "inbox empty: All caught up")
shot("u2_04_empty")
win._close(); root.update()

# the modal Add dialog still works and checks fields inline
dlg = DocumentDialog(root, arc, files=[paths[0]]); dlg.geometry("+0+0"); root.update()
dlg.type_entry.set("Operation Timbang Plus"); dlg._commit_type(); root.update()
yf = next(f for f in dlg._fields if f["data_type"] == "year")
dlg._widgets[yf["id"]]["set"]("26"); dlg._save(False); root.update()
ok(dlg.result is None and yf["id"] in dlg._errors, f"bad year shown inline: {dlg._errors}")
shot("u2_05_add_dialog_error")
dlg._widgets[yf["id"]]["set"]("2026"); dlg._save(False); root.update()
ok(dlg.result is not None, "saved after fixing the year")

root.destroy()
print("ERRORS:", "none" if not errors else "\n".join(errors))
print("ALL PASSED" if all(results) and not errors else "SOME FAILED")
