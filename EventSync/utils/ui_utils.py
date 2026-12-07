"""
utils/ui_utils.py
--------------------
Shared Tkinter/ttk helpers so every dashboard/window looks consistent
without repeating styling code. Kept deliberately simple (no external GUI
framework) per the project brief.
"""

import tkinter as tk
from tkinter import ttk, messagebox

from config import (
    COLOR_PRIMARY, COLOR_PRIMARY_LIGHT, COLOR_ACCENT, COLOR_BG,
    COLOR_CARD_BG, COLOR_TEXT, COLOR_MUTED, FONT_FAMILY,
)


def apply_theme(root):
    """Apply a consistent ttk theme across the whole application."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(bg=COLOR_BG)

    style.configure("TFrame", background=COLOR_BG)
    style.configure("Card.TFrame", background=COLOR_CARD_BG, relief="flat")
    style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT,
                     font=(FONT_FAMILY, 10))
    style.configure("Card.TLabel", background=COLOR_CARD_BG, foreground=COLOR_TEXT,
                     font=(FONT_FAMILY, 10))
    style.configure("Header.TLabel", background=COLOR_PRIMARY, foreground="white",
                     font=(FONT_FAMILY, 16, "bold"))
    style.configure("Title.TLabel", background=COLOR_BG, foreground=COLOR_PRIMARY,
                     font=(FONT_FAMILY, 14, "bold"))
    style.configure("CardValue.TLabel", background=COLOR_CARD_BG, foreground=COLOR_PRIMARY,
                     font=(FONT_FAMILY, 22, "bold"))
    style.configure("CardTitle.TLabel", background=COLOR_CARD_BG, foreground=COLOR_MUTED,
                     font=(FONT_FAMILY, 10, "bold"))
    style.configure("TButton", font=(FONT_FAMILY, 10), padding=6)
    style.configure("Accent.TButton", font=(FONT_FAMILY, 10, "bold"))
    style.configure("Treeview", font=(FONT_FAMILY, 10), rowheight=26)
    style.configure("Treeview.Heading", font=(FONT_FAMILY, 10, "bold"))
    style.configure("TNotebook.Tab", font=(FONT_FAMILY, 10, "bold"), padding=(12, 6))


def center_window(win, width, height):
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    x = (screen_w // 2) - (width // 2)
    y = (screen_h // 2) - (height // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")


def make_header(parent, title_text, subtitle_text=None):
    header = tk.Frame(parent, bg=COLOR_PRIMARY, height=64)
    header.pack(side="top", fill="x")
    header.pack_propagate(False)
    tk.Label(header, text=title_text, bg=COLOR_PRIMARY, fg="white",
              font=(FONT_FAMILY, 16, "bold")).pack(side="left", padx=20)
    if subtitle_text:
        tk.Label(header, text=subtitle_text, bg=COLOR_PRIMARY, fg="#D6E4F0",
                  font=(FONT_FAMILY, 10)).pack(side="left", padx=4)
    return header


def make_stat_card(parent, title, value, color=COLOR_PRIMARY):
    card = tk.Frame(parent, bg=COLOR_CARD_BG, highlightbackground="#DDE3EA",
                     highlightthickness=1, bd=0)
    tk.Label(card, text=str(value), bg=COLOR_CARD_BG, fg=color,
              font=(FONT_FAMILY, 22, "bold")).pack(pady=(14, 0))
    tk.Label(card, text=title, bg=COLOR_CARD_BG, fg=COLOR_MUTED,
              font=(FONT_FAMILY, 10, "bold")).pack(pady=(2, 14))
    return card


def populate_treeview(tree, columns, rows, row_key=None):
    """
    Clear and repopulate a ttk.Treeview.
    columns: list of column keys matching sqlite3.Row/dict keys.
    rows: iterable of sqlite3.Row or dict.
    row_key: optional column name whose value is stored as the Treeview
    item's iid (as string) so callers can retrieve the underlying id easily.
    """
    for item in tree.get_children():
        tree.delete(item)
    for row in rows:
        values = [row[c] if row[c] is not None else "" for c in columns]
        iid = str(row[row_key]) if row_key else None
        if iid is not None:
            tree.insert("", "end", iid=iid, values=values)
        else:
            tree.insert("", "end", values=values)


def info(title, message):
    messagebox.showinfo(title, message)


def error(title, message):
    messagebox.showerror(title, message)


def warn(title, message):
    messagebox.showwarning(title, message)


def confirm(title, message):
    return messagebox.askyesno(title, message)


def labeled_entry(parent, label_text, row, column=0, width=28, show=None):
    tk.Label(parent, text=label_text, bg=parent["bg"] if "bg" in parent.keys() else COLOR_BG,
              font=(FONT_FAMILY, 10)).grid(row=row, column=column, sticky="w", padx=6, pady=6)
    entry = ttk.Entry(parent, width=width, show=show)
    entry.grid(row=row, column=column + 1, sticky="w", padx=6, pady=6)
    return entry
