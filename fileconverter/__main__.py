from __future__ import annotations

import sys
import traceback
from pathlib import Path


def log_startup_error(report: str) -> Path | None:
    try:
        from platformdirs import user_data_dir

        folder = Path(user_data_dir("FileConverter", appauthor=False))
        folder.mkdir(parents=True, exist_ok=True)
        log_file = folder / "error.log"
        log_file.write_text(report, encoding="utf-8")
        return log_file
    except Exception:
        return None


def show_error_dialog(message: str) -> None:
    try:
        from PySide6.QtWidgets import QApplication, QMessageBox

        QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, "File Converter could not start", message)
    except Exception:
        pass


def main() -> int:
    try:
        from fileconverter.app import run

        return run()
    except Exception:
        report = traceback.format_exc()
        log_file = log_startup_error(report)
        if sys.stderr:
            print(report, file=sys.stderr)
        location = str(log_file) if log_file else "(the log file could not be written)"
        show_error_dialog(
            "Something went wrong while starting the app.\n\n"
            f"Details were saved to:\n{location}"
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
