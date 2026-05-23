import tkinter.ttk as ttk
from tkinter import font


COLOR_PRIMARY = "#2C3E50"
COLOR_ACCENT = "#3498DB"
COLOR_ACCENT_HOVER = "#2980B9"
COLOR_BG = "#F5F6FA"
COLOR_CARD = "#FFFFFF"
COLOR_DANGER = "#E74C3C"
COLOR_SUCCESS = "#27AE60"
COLOR_TEXT = "#2C3E50"
COLOR_TEXT_SECONDARY = "#7F8C8D"
COLOR_BORDER = "#E0E0E0"


def setup_theme():
    style = ttk.Style()
    style.theme_use("clam")

    default_font = font.nametofont("TkDefaultFont")
    default_font.configure(family="Microsoft YaHei UI", size=10)

    style.configure(".", font=default_font, background=COLOR_BG, foreground=COLOR_TEXT)

    style.configure("TFrame", background=COLOR_BG)
    style.configure("Card.TFrame", background=COLOR_CARD, relief="solid", borderwidth=1)
    style.configure("Header.TLabel", font=(default_font.actual("family"), 12, "bold"), foreground=COLOR_PRIMARY, background=COLOR_BG)
    style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT)
    style.configure("Card.TLabel", background=COLOR_CARD, foreground=COLOR_TEXT)
    style.configure("Title.TLabel", background=COLOR_BG, foreground=COLOR_TEXT)
    style.configure("Accent.TLabel", background=COLOR_BG, foreground=COLOR_ACCENT)

    style.configure("TButton", padding=(10, 4), background=COLOR_CARD, foreground=COLOR_TEXT, borderwidth=1, focusthickness=0)
    style.map("TButton", background=[("active", COLOR_BORDER)])

    style.configure("Accent.TButton", padding=(10, 4), background=COLOR_ACCENT, foreground="white", borderwidth=0, focusthickness=0)
    style.map("Accent.TButton", background=[("active", COLOR_ACCENT_HOVER)])

    style.configure("Danger.TButton", padding=(10, 4), background=COLOR_DANGER, foreground="white", borderwidth=0, focusthickness=0)
    style.map("Danger.TButton", background=[("active", "#C0392B")])

    style.configure("Small.TButton", padding=(2, 0), width=2, background=COLOR_CARD, foreground=COLOR_TEXT, borderwidth=1)
    style.map("Small.TButton", background=[("active", COLOR_BORDER)])

    style.configure("Treeview", background=COLOR_CARD, foreground=COLOR_TEXT, rowheight=32, fieldbackground=COLOR_CARD, borderwidth=0)
    style.configure("Treeview.Heading", background=COLOR_PRIMARY, foreground="white", padding=(8, 6), font=(default_font.actual("family"), 10, "bold"))
    style.map("Treeview", background=[("selected", COLOR_ACCENT)], foreground=[("selected", "white")])

    style.configure("TEntry", fieldbackground=COLOR_CARD, foreground=COLOR_TEXT, borderwidth=1, padding=4)
    style.map("TEntry", fieldbackground=[("focus", "white")])

    style.configure("TCombobox", fieldbackground=COLOR_CARD, foreground=COLOR_TEXT, padding=4)
    style.map("TCombobox", fieldbackground=[("focus", "white")])

    style.configure("TLabelframe", background=COLOR_BG, foreground=COLOR_ACCENT, borderwidth=1, relief="solid")
    style.configure("TLabelframe.Label", background=COLOR_BG, foreground=COLOR_ACCENT, font=(default_font.actual("family"), 11, "bold"))

    style.configure("TSpinbox", fieldbackground=COLOR_CARD, foreground=COLOR_TEXT, padding=4)

    style.configure("StatusBar.TLabel", background=COLOR_PRIMARY, foreground="white", padding=(10, 4))
    style.configure("Search.TEntry", fieldbackground=COLOR_CARD, foreground=COLOR_TEXT, padding=6)
    style.configure("Category.TCombobox", fieldbackground=COLOR_CARD, foreground=COLOR_TEXT, padding=4)