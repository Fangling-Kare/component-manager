import webbrowser
import os


def open_link(url: str):
    if url:
        webbrowser.open(url)


def open_file(path: str):
    if path and os.path.exists(path):
        os.startfile(path)