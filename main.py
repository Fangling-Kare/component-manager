import tkinter as tk
from database.db_manager import init_db
from ui.theme import setup_theme
from ui.main_window import MainWindow


def main():
    init_db()

    root = tk.Tk()
    setup_theme()
    app = MainWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()