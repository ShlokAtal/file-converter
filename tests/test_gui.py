import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PIL import Image
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from fileconverter.combine import MAX_FILES
from fileconverter.gui import MainWindow, supported_formats_text
from fileconverter.registry import default_registry
from fileconverter.store import LocalStore


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def make_settings(tmp_path):
    return QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)


def make_window(tmp_path, settings=None, store=None):
    store = store or LocalStore(tmp_path / "store")
    settings = settings or make_settings(tmp_path)
    return MainWindow(default_registry(), store, tmp_path / "out", settings=settings)


def make_png(path, color=(0, 128, 255)):
    Image.new("RGB", (4, 4), color).save(path)
    return path


def finish(window, qapp):
    if window.worker is not None:
        window.worker.wait()
    qapp.processEvents()
    qapp.processEvents()


def choose_format(window, ext):
    index = window.format_box.findData(ext)
    assert index >= 0, f"no format option for {ext}"
    window.format_box.setCurrentIndex(index)


def test_png_offers_jpg_and_converts(qapp, tmp_path):
    src = make_png(tmp_path / "pic.png")
    window = make_window(tmp_path)
    window.add_files([src])
    assert window.format_box.findData("jpg") >= 0
    choose_format(window, "jpg")
    assert window.convert_button.isEnabled()


def test_unsupported_file_explains_why(qapp, tmp_path):
    src = tmp_path / "archive.zip"
    src.write_bytes(b"PK test")
    window = make_window(tmp_path)
    window.add_files([src])
    assert window.format_box.count() == 0
    assert not window.convert_button.isEnabled()
    assert ".zip" in window.hint_label.text()


def test_private_conversion_saves_file_and_keeps_no_copy(qapp, tmp_path):
    src = make_png(tmp_path / "pic.png")
    store = LocalStore(tmp_path / "store")
    window = make_window(tmp_path, store=store)
    window.add_files([src])
    choose_format(window, "jpg")
    window.private_box.setChecked(True)
    window.run_conversion()
    finish(window, qapp)
    assert (tmp_path / "out" / "pic.jpg").exists()
    assert store.list_files() == []
    assert window.last_output == tmp_path / "out" / "pic.jpg"


def test_batch_converts_every_file(qapp, tmp_path):
    files = [make_png(tmp_path / f"pic{i}.png", (i * 40, 0, 0)) for i in range(3)]
    window = make_window(tmp_path)
    window.add_files(files)
    choose_format(window, "jpg")
    window.run_conversion()
    finish(window, qapp)
    for i in range(3):
        assert (tmp_path / "out" / f"pic{i}.jpg").exists()


def test_combine_images_into_one_pdf(qapp, tmp_path):
    files = [make_png(tmp_path / "one.png"), make_png(tmp_path / "two.png", (255, 0, 0))]
    window = make_window(tmp_path)
    window.add_files(files)
    window.combine_box.setChecked(True)
    choose_format(window, "pdf")
    window.run_conversion()
    finish(window, qapp)
    combined = tmp_path / "out" / "Combined.pdf"
    assert combined.exists()
    assert combined.read_bytes()[:4] == b"%PDF"


def test_too_many_files_are_rejected(qapp, tmp_path):
    files = [make_png(tmp_path / f"img{i}.png", (i, 0, 0)) for i in range(MAX_FILES + 1)]
    window = make_window(tmp_path)
    window.add_files(files)
    assert window.current_files() == []
    assert str(MAX_FILES) in window.statusBar().currentMessage()


def test_remove_selected_file(qapp, tmp_path):
    files = [make_png(tmp_path / "a.png"), make_png(tmp_path / "b.png", (9, 9, 9))]
    window = make_window(tmp_path)
    window.add_files(files)
    window.file_list.item(0).setSelected(True)
    window.remove_selected()
    assert window.current_files() == [files[1]]


def test_theme_toggle_switches_mode(qapp, tmp_path):
    window = make_window(tmp_path)
    assert window.dark is False
    window.toggle_theme()
    assert window.dark is True
    assert window.theme_button.text() == "Light mode"


def test_output_folder_is_remembered(qapp, tmp_path):
    settings = make_settings(tmp_path)
    first = make_window(tmp_path, settings=settings)
    chosen = tmp_path / "chosen"
    first.set_output_folder(chosen)
    second = make_window(tmp_path, settings=settings)
    assert second.out_dir == chosen


def test_supported_formats_text_lists_png_and_pdf(qapp, tmp_path):
    text = supported_formats_text(default_registry())
    assert "PNG" in text and "PDF" in text
