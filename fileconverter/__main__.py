import sys
from pathlib import Path

from platformdirs import user_data_dir
from PySide6.QtWidgets import QApplication

from fileconverter.gui import MainWindow
from fileconverter.registry import default_registry
from fileconverter.store import LocalStore


def main() -> int:
    app = QApplication(sys.argv)
    store = LocalStore(Path(user_data_dir("FileConverter")))
    window = MainWindow(default_registry(), store, Path.home() / "Converted Files")
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())