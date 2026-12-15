"""ui/theme.py - one look for every window: colours, fonts and ttk styles.

Built on the 'clam' theme (ships with Tk, no extra package) so colours can be set freely.
Call apply(root) once, right after tk.Tk(). Windows use the style names below, e.g.
ttk.Button(..., style="Accent.TButton").
"""
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

# ---- colours (same navy as the browser view, so both look like one product)
ACCENT = "#1f4e79"
ACCENT_HOVER = "#173b5c"
ACCENT_SOFT = "#e6eef7"        # selected row, active nav item
ACCENT_SOFT_2 = "#dfe9f5"
BG = "#eef1f4"                 # window background
SURFACE = "#ffffff"            # toolbar, cards, table
SIDEBAR = "#f7f9fb"
BORDER = "#d9dee5"
BORDER_STRONG = "#c9d0d9"
TEXT = "#1b2430"
MUTED = "#5b6675"              # 5.9:1 on white
STRIPE = "#f8fafc"
DANGER = "#b42318"
WARN_BG = "#fff6e5"
WARN_BORDER = "#f1d39a"
WARN_TEXT = "#6b4500"
WARN_BTN = "#8a5a00"
CONF_BG = "#fdecea"
CONF_TEXT = "#9f1d14"
NEEDS_BG = "#fff1db"
NEEDS_TEXT = "#7a4b00"
OK = "#1a7f37"
BADGE = "#c2410c"

# colour dots for document types, given out by type id so a type keeps its colour
TYPE_COLOURS = ["#1f6fb2", "#7c3aed", "#b45309", "#0f766e", "#be185d", "#4d7c0f",
                "#0369a1", "#9333ea", "#a16207", "#64748b"]


def type_colour(type_id):
    if not type_id:
        return "#94a3b8"
    return TYPE_COLOURS[int(type_id) % len(TYPE_COLOURS)]


FONTS = {}


def _family():
    families = set(tkfont.families())
    for f in ("Segoe UI", "Inter", "DejaVu Sans", "Helvetica"):
        if f in families:
            return f
    return tkfont.nametofont("TkDefaultFont").cget("family")


def apply(root):
    """Set fonts, colours and every named style. Safe to call more than once."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        return style
    fam = _family()
    size = 10 if sys.platform.startswith("win") else 10
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        try:
            tkfont.nametofont(name).configure(family=fam, size=size)
        except tk.TclError:
            pass
    FONTS["base"] = tkfont.nametofont("TkDefaultFont")
    FONTS["small"] = tkfont.Font(root, family=fam, size=size - 1)
    FONTS["bold"] = tkfont.Font(root, family=fam, size=size, weight="bold")
    FONTS["section"] = tkfont.Font(root, family=fam, size=size - 2, weight="bold")
    FONTS["title"] = tkfont.Font(root, family=fam, size=size + 3, weight="bold")
    FONTS["h1"] = tkfont.Font(root, family=fam, size=size + 5, weight="bold")
    FONTS["big"] = tkfont.Font(root, family=fam, size=size + 8, weight="bold")

    scale = root.winfo_fpixels("1i") / 96
    px = lambda n: int(round(n * scale))        # noqa: E731

    root.configure(bg=BG)
    # classic Tk widgets (Listbox, Text, Canvas, Menu) read these
    root.option_add("*Listbox.background", SURFACE)
    root.option_add("*Listbox.foreground", TEXT)
    root.option_add("*Listbox.selectBackground", ACCENT_SOFT_2)
    root.option_add("*Listbox.selectForeground", ACCENT_HOVER)
    root.option_add("*Listbox.highlightThickness", 0)
    root.option_add("*Listbox.borderWidth", 0)
    root.option_add("*Listbox.relief", "flat")
    root.option_add("*Listbox.activeStyle", "none")
    root.option_add("*Text.background", SURFACE)
    root.option_add("*Text.foreground", TEXT)
    root.option_add("*Text.selectBackground", ACCENT_SOFT_2)
    root.option_add("*Text.highlightThickness", 0)
    root.option_add("*Toplevel.background", BG)

    style.configure(".", background=BG, foreground=TEXT, font=FONTS["base"], bordercolor=BORDER,
                    lightcolor=BG, darkcolor=BG, troughcolor=BG, focuscolor=ACCENT,
                    selectbackground=ACCENT_SOFT_2, selectforeground=TEXT, insertcolor=TEXT)
    style.map(".", foreground=[("disabled", "#9aa3ae")])

    # frames and labels
    for name, bg in (("Surface", SURFACE), ("Sidebar", SIDEBAR), ("Warn", WARN_BG)):
        style.configure(f"{name}.TFrame", background=bg)
        style.configure(f"{name}.TLabel", background=bg, foreground=TEXT)
        style.configure(f"{name}Muted.TLabel", background=bg, foreground=MUTED)
    style.configure("Card.TFrame", background=SURFACE, bordercolor=BORDER, relief="solid", borderwidth=1)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("H1.TLabel", font=FONTS["h1"])
    style.configure("Section.TLabel", background=SIDEBAR, foreground=MUTED, font=FONTS["section"])
    style.configure("SurfaceSection.TLabel", background=SURFACE, foreground=MUTED, font=FONTS["section"])
    style.configure("Title.TLabel", background=SURFACE, font=FONTS["title"])
    style.configure("Big.TLabel", background=STRIPE, font=FONTS["big"])
    style.configure("Stat.TFrame", background=STRIPE)
    style.configure("StatMuted.TLabel", background=STRIPE, foreground=MUTED, font=FONTS["small"])
    style.configure("Warn.TLabel", foreground=WARN_TEXT)
    style.configure("WarnBold.TLabel", background=WARN_BG, foreground=WARN_TEXT, font=FONTS["bold"])
    style.configure("Status.TFrame", background=SURFACE)
    style.configure("Status.TLabel", background=SURFACE, foreground=MUTED, font=FONTS["small"])
    style.configure("Badge.TLabel", background="#eef1f5", foreground=TEXT, font=FONTS["small"], padding=(px(8), px(1)))
    style.configure("Conf.TLabel", background=CONF_BG, foreground=CONF_TEXT, font=FONTS["small"], padding=(px(8), px(1)))
    style.configure("Needs.TLabel", background=NEEDS_BG, foreground=NEEDS_TEXT, font=FONTS["small"], padding=(px(8), px(1)))

    # buttons
    pad = (px(14), px(6))
    style.configure("TButton", background=SURFACE, foreground=TEXT, bordercolor=BORDER_STRONG,
                    lightcolor=SURFACE, darkcolor=SURFACE, padding=pad, relief="solid", borderwidth=1)
    style.map("TButton",
              background=[("disabled", BG), ("pressed", "#e3e8ee"), ("active", "#f1f4f8")],
              lightcolor=[("active", "#f1f4f8")], darkcolor=[("active", "#f1f4f8")],
              bordercolor=[("focus", ACCENT)])
    style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff", bordercolor=ACCENT,
                    lightcolor=ACCENT, darkcolor=ACCENT, font=FONTS["bold"])
    style.map("Accent.TButton",
              background=[("disabled", "#8aa3bb"), ("pressed", "#122f4a"), ("active", ACCENT_HOVER)],
              lightcolor=[("active", ACCENT_HOVER)], darkcolor=[("active", ACCENT_HOVER)],
              foreground=[("disabled", "#eef2f6")], bordercolor=[("focus", "#0d2236")])
    style.configure("Warn.TButton", background=WARN_BTN, foreground="#ffffff", bordercolor=WARN_BTN,
                    lightcolor=WARN_BTN, darkcolor=WARN_BTN, padding=(px(12), px(3)), font=FONTS["bold"])
    style.map("Warn.TButton", background=[("active", "#6e4800")], lightcolor=[("active", "#6e4800")],
              darkcolor=[("active", "#6e4800")])
    style.configure("WarnGhost.TButton", background=WARN_BG, foreground=WARN_TEXT, bordercolor="#e2bd73",
                    lightcolor=WARN_BG, darkcolor=WARN_BG, padding=(px(10), px(3)))
    style.map("WarnGhost.TButton", background=[("active", "#fcecc9")])
    style.configure("Link.TButton", background=BG, foreground=ACCENT, borderwidth=0, padding=(px(4), px(2)),
                    lightcolor=BG, darkcolor=BG, bordercolor=BG)
    style.map("Link.TButton", foreground=[("active", ACCENT_HOVER)], background=[("active", BG)])
    style.configure("Chip.TButton", background="#e8f0f9", foreground=ACCENT_HOVER, bordercolor="#b9cbe0",
                    lightcolor="#e8f0f9", darkcolor="#e8f0f9", padding=(px(10), px(2)))
    style.map("Chip.TButton", background=[("active", "#d7e5f4")])
    style.configure("Tag.TButton", background=STRIPE, foreground=TEXT, bordercolor=BORDER,
                    lightcolor=STRIPE, darkcolor=STRIPE, padding=(px(8), px(1)), font=FONTS["small"])
    style.map("Tag.TButton", background=[("active", ACCENT_SOFT)])
    style.configure("Icon.TButton", padding=(px(8), px(6)))
    style.configure("Ghost.TButton", background=SURFACE, foreground=MUTED, borderwidth=0, padding=(px(6), px(4)),
                    lightcolor=SURFACE, darkcolor=SURFACE, bordercolor=SURFACE)
    style.map("Ghost.TButton", background=[("active", "#eef1f5")], foreground=[("active", TEXT)])
    # sidebar navigation: flat, left aligned, highlighted when active
    for name, bg, fg, font in (("Nav", SIDEBAR, TEXT, FONTS["base"]),
                               ("NavActive", ACCENT_SOFT_2, ACCENT_HOVER, FONTS["bold"])):
        style.configure(f"{name}.TButton", background=bg, foreground=fg, borderwidth=0, anchor="w",
                        padding=(px(10), px(5)), lightcolor=bg, darkcolor=bg, bordercolor=bg, font=font)
        style.map(f"{name}.TButton", background=[("active", "#e9eef5" if name == "Nav" else bg)],
                  lightcolor=[("active", "#e9eef5" if name == "Nav" else bg)],
                  darkcolor=[("active", "#e9eef5" if name == "Nav" else bg)])
    style.configure("TMenubutton", background=SURFACE, bordercolor=BORDER_STRONG, lightcolor=SURFACE,
                    darkcolor=SURFACE, padding=(px(10), px(6)), relief="solid", arrowcolor=TEXT)
    style.map("TMenubutton", background=[("active", "#f1f4f8"), ("disabled", BG)])
    style.configure("TCheckbutton", background=BG, indicatorbackground=SURFACE, indicatorforeground=ACCENT)
    style.configure("Sidebar.TCheckbutton", background=SIDEBAR)
    style.configure("Surface.TCheckbutton", background=SURFACE)
    style.map("Surface.TCheckbutton", background=[("active", SURFACE)])
    style.configure("FormHint.TLabel", background=SURFACE, foreground=MUTED, font=FONTS["small"])
    style.configure("FormError.TLabel", background=SURFACE, foreground=DANGER, font=FONTS["small"])
    style.configure("Surface.TButton", background=SURFACE)
    style.configure("SurfaceLink.TButton", background=SURFACE, foreground=ACCENT, borderwidth=0,
                    padding=(px(4), px(2)), lightcolor=SURFACE, darkcolor=SURFACE, bordercolor=SURFACE)
    style.map("SurfaceLink.TButton", foreground=[("active", ACCENT_HOVER)], background=[("active", SURFACE)])

    # inputs
    style.configure("TEntry", fieldbackground=SURFACE, bordercolor=BORDER_STRONG, lightcolor=SURFACE,
                    darkcolor=SURFACE, padding=(px(8), px(5)))
    style.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
    style.configure("Search.TEntry", padding=(px(30), px(7), px(8), px(7)))
    style.configure("TCombobox", fieldbackground=SURFACE, background=SURFACE, bordercolor=BORDER_STRONG,
                    lightcolor=SURFACE, darkcolor=SURFACE, arrowcolor=TEXT, padding=(px(8), px(5)))
    style.map("TCombobox", fieldbackground=[("readonly", SURFACE)], selectbackground=[("readonly", SURFACE)],
              selectforeground=[("readonly", TEXT)], bordercolor=[("focus", ACCENT)],
              background=[("active", "#f1f4f8")])
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT_SOFT_2)
    root.option_add("*TCombobox*Listbox.selectForeground", TEXT)
    style.configure("TSpinbox", fieldbackground=SURFACE, bordercolor=BORDER_STRONG, arrowcolor=TEXT)

    # table
    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE, foreground=TEXT,
                    bordercolor=BORDER, lightcolor=SURFACE, darkcolor=SURFACE, rowheight=px(30))
    style.map("Treeview", background=[("selected", ACCENT_SOFT)], foreground=[("selected", TEXT)])
    style.configure("Treeview.Heading", background="#f6f8fa", foreground="#4a5563", font=FONTS["bold"],
                    bordercolor=BORDER, lightcolor="#f6f8fa", darkcolor="#f6f8fa", relief="flat",
                    padding=(px(8), px(6)))
    style.map("Treeview.Heading", background=[("active", "#edf1f5")])

    # other
    style.configure("TLabelframe", background=BG, bordercolor=BORDER)
    style.configure("TLabelframe.Label", background=BG, foreground=MUTED, font=FONTS["bold"])
    style.configure("TNotebook", background=BG, bordercolor=BORDER)
    style.configure("TNotebook.Tab", background=BG, padding=(px(12), px(5)))
    style.map("TNotebook.Tab", background=[("selected", SURFACE)])
    style.configure("TProgressbar", background=ACCENT, troughcolor="#e3e8ee", bordercolor="#e3e8ee",
                    lightcolor=ACCENT, darkcolor=ACCENT)
    style.configure("Vertical.TScrollbar", background=BG, troughcolor=SURFACE, bordercolor=SURFACE,
                    arrowcolor=MUTED, lightcolor=BG, darkcolor=BG, gripcount=0)
    style.configure("Horizontal.TScrollbar", background=BG, troughcolor=SURFACE, bordercolor=SURFACE,
                    arrowcolor=MUTED, lightcolor=BG, darkcolor=BG, gripcount=0)
    style.configure("TPanedwindow", background=BORDER)
    style.configure("Sash", sashthickness=px(1), gripcount=0)
    style.configure("TSeparator", background=BORDER)
    return style
