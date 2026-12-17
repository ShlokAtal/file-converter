import pytest
from docx import Document
from PIL import Image
from pypdf import PdfReader

from fileconverter.combine import MAX_FILES, combine_files, combine_targets
from fileconverter.store import LocalStore


def make_png(path, color=(0, 128, 255)):
    Image.new("RGB", (8, 8), color).save(path)
    return path


def make_csv(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def test_combine_targets_rules():
    assert combine_targets(["png", "jpg"]) == ["pdf"]
    assert combine_targets(["pdf", "png"]) == ["pdf"]
    assert combine_targets(["pdf", "docx"]) == ["txt"]
    assert combine_targets(["csv", "json"]) == ["csv", "json", "xlsx"]
    assert combine_targets(["docx", "csv"]) == []
    assert combine_targets(["zip"]) == []


def test_csv_files_combine_into_one(tmp_path):
    a = make_csv(tmp_path / "a.csv", "name,age\nAna,30\n")
    b = make_csv(tmp_path / "b.csv", "name,age\nBen,25\n")
    out = combine_files(LocalStore(tmp_path / "store"), [a, b], "csv", tmp_path / "out", private=False)
    assert out.name == "Combined.csv"
    assert out.read_text(encoding="utf-8-sig").splitlines() == ["name,age", "Ana,30", "Ben,25"]


def test_images_and_pdf_combine_into_one_pdf(tmp_path):
    first = make_png(tmp_path / "one.png")
    second = make_png(tmp_path / "two.png", (255, 0, 0))
    store = LocalStore(tmp_path / "store")
    pdf = combine_files(store, [first, second], "pdf", tmp_path / "out", private=False)
    mixed = combine_files(store, [pdf, first], "pdf", tmp_path / "out2", private=False)
    assert len(PdfReader(str(mixed)).pages) == 3


def test_docx_files_combine_into_text(tmp_path):
    docs = []
    for name, text in (("a.docx", "First letter"), ("b.docx", "Second letter")):
        document = Document()
        document.add_paragraph(text)
        path = tmp_path / name
        document.save(str(path))
        docs.append(path)
    out = combine_files(LocalStore(tmp_path / "store"), docs, "txt", tmp_path / "out", private=False)
    text = out.read_text(encoding="utf-8")
    assert "First letter" in text and "Second letter" in text


def test_private_combine_keeps_no_copies(tmp_path):
    a = make_csv(tmp_path / "a.csv", "x\n1\n")
    b = make_csv(tmp_path / "b.csv", "x\n2\n")
    store = LocalStore(tmp_path / "store")
    combine_files(store, [a, b], "json", tmp_path / "out", private=True)
    assert store.list_files() == []
    assert list(store.files_dir.iterdir()) == []


def test_file_count_limits_are_enforced(tmp_path):
    store = LocalStore(tmp_path / "store")
    one = make_png(tmp_path / "one.png")
    with pytest.raises(ValueError):
        combine_files(store, [one], "pdf", tmp_path / "out", private=False)
    many = [make_png(tmp_path / f"img{i}.png", (i, 0, 0)) for i in range(MAX_FILES + 1)]
    with pytest.raises(ValueError):
        combine_files(store, many, "pdf", tmp_path / "out", private=False)


def test_incompatible_files_are_rejected(tmp_path):
    png = make_png(tmp_path / "one.png")
    csv = make_csv(tmp_path / "a.csv", "x\n1\n")
    with pytest.raises(ValueError):
        combine_files(LocalStore(tmp_path / "store"), [png, csv], "pdf", tmp_path / "out", private=False)
