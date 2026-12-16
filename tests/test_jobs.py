import pytest
from PIL import Image

from fileconverter.jobs import convert_file
from fileconverter.registry import UnsupportedConversion, default_registry
from fileconverter.store import LocalStore


def make_png(path):
    Image.new("RGB", (8, 8), (0, 128, 255)).save(path)


def test_conversion_writes_output_to_out_dir(tmp_path):
    src = tmp_path / "pic.png"
    make_png(src)
    store = LocalStore(tmp_path / "store")
    out = convert_file(default_registry(), store, src, "jpg", tmp_path / "out", private=False)
    assert out == tmp_path / "out" / "pic.jpg"
    assert out.exists()


def test_existing_output_gets_a_new_name(tmp_path):
    src = tmp_path / "pic.png"
    make_png(src)
    store = LocalStore(tmp_path / "store")
    out_dir = tmp_path / "out"
    first = convert_file(default_registry(), store, src, "jpg", out_dir, private=False)
    second = convert_file(default_registry(), store, src, "jpg", out_dir, private=False)
    assert first.name == "pic.jpg"
    assert second.name == "pic (1).jpg"


def test_normal_conversion_keeps_copy_in_store(tmp_path):
    src = tmp_path / "pic.png"
    make_png(src)
    store = LocalStore(tmp_path / "store")
    convert_file(default_registry(), store, src, "jpg", tmp_path / "out", private=False)
    assert len(store.list_files()) == 1


def test_private_conversion_leaves_nothing_in_store(tmp_path):
    src = tmp_path / "passport.png"
    make_png(src)
    store = LocalStore(tmp_path / "store")
    out = convert_file(default_registry(), store, src, "jpg", tmp_path / "out", private=True)
    assert out.exists()
    assert store.list_files() == []
    assert list(store.files_dir.iterdir()) == []
    assert list(store.temp_dir.iterdir()) == []


def test_unsupported_pair_stores_nothing(tmp_path):
    src = tmp_path / "notes.txt"
    src.write_text("hello")
    store = LocalStore(tmp_path / "store")
    with pytest.raises(UnsupportedConversion):
        convert_file(default_registry(), store, src, "png", tmp_path / "out", private=False)
    assert store.list_files() == []
    assert list(store.files_dir.iterdir()) == []