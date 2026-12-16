import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication

from fileconverter.gui import MainWindow
from fileconverter.registry import default_registry
from fileconverter.store import LocalStore


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def finish(window, qapp):
    if window.worker is not None:
        window.worker.wait()
    qapp.processEvents()


def choose(window, ext):
    for button in window.chip_group.buttons():
        if button.property("ext") == ext:
            button.setChecked(True)
            return
    raise AssertionError(f"no format chip for {ext}")


def test_selecting_png_shows_format_chips(qapp, tmp_path):
    src = tmp_path / "pic.png"
    Image.new("RGB", (4, 4)).save(src)
    window = MainWindow(default_registry(), LocalStore(tmp_path / "store"), tmp_path / "out")
    window.load_file(src)
    exts = [button.property("ext") for button in window.chip_group.buttons()]
    assert "jpg" in exts
    assert window.convert_button.isEnabled()


def test_unsupported_file_disables_convert(qapp, tmp_path):
    src = tmp_path / "notes.pdf"
    src.write_bytes(b"%PDF-1.4 test")
    window = MainWindow(default_registry(), LocalStore(tmp_path / "store"), tmp_path / "out")
    window.load_file(src)
    assert window.chip_group.buttons() == []
    assert not window.convert_button.isEnabled()


def test_private_conversion_from_window_saves_file(qapp, tmp_path):
    src = tmp_path / "pic.png"
    Image.new("RGB", (4, 4)).save(src)
    store = LocalStore(tmp_path / "store")
    window = MainWindow(default_registry(), store, tmp_path / "out")
    window.load_file(src)
    choose(window, "jpg")
    window.private_box.setChecked(True)
    window.run_conversion()
    finish(window, qapp)
    assert (tmp_path / "out" / "pic.jpg").exists()
    assert store.list_files() == []
    assert window.last_output == tmp_path / "out" / "pic.jpg"


def test_theme_toggle_switches_mode(qapp, tmp_path):
    window = MainWindow(default_registry(), LocalStore(tmp_path / "store"), tmp_path / "out")
    assert window.dark is False
    window.toggle_theme()
    assert window.dark is True
    assert window.theme_button.text() == "Light mode"
