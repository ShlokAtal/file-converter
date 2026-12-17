from __future__ import annotations

import sys
from pathlib import Path

from platformdirs import user_data_dir
from PySide6.QtWidgets import QApplication

from fileconverter.gui import MainWindow
from fileconverter.registry import default_registry
from fileconverter.store import LocalStore


def data_dir() -> Path:
    return Path(user_data_dir("FileConverter", appauthor=False))


def run() -> int:
    app = QApplication(sys.argv)
    store = LocalStore(data_dir())
    window = MainWindow(default_registry(), store, Path.home() / "Converted Files")
    window.show()
    return app.exec()
