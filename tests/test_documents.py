import pytest
from docx import Document
from PIL import Image

from fileconverter.handlers import documents
from fileconverter.handlers.documents import convert_document, libreoffice_available
from fileconverter.jobs import convert_file
from fileconverter.registry import default_registry
from fileconverter.store import LocalStore

needs_libreoffice = pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice is not installed")


def make_docx(path, *lines):
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    document.save(str(path))
    return path


def test_word_offers_text_and_html_without_libreoffice():
    outputs = default_registry().outputs_for("docx")
    assert "txt" in outputs and "html" in outputs


def test_pdf_offers_text_word_html_and_images():
    outputs = set(default_registry().outputs_for("pdf"))
    assert outputs == {"txt", "md", "docx", "html", "png", "jpg", "tiff"}


def test_libreoffice_routes_hidden_when_missing(monkeypatch):
    def missing():
        raise RuntimeError("LibreOffice was not found.")

    monkeypatch.setattr(documents, "find_libreoffice", missing)
    assert default_registry().outputs_for("docx") == ["html", "txt"]
    assert default_registry().outputs_for("pptx") == []


def test_docx_to_text(tmp_path):
    src = make_docx(tmp_path / "letter.docx", "Dear team", "Thanks")
    out = convert_file(default_registry(), LocalStore(tmp_path / "store"), src, "txt", tmp_path / "out", private=False)
    assert out.read_text(encoding="utf-8").splitlines() == ["Dear team", "Thanks"]


def test_docx_to_html_escapes_text(tmp_path):
    src = make_docx(tmp_path / "note.docx", "Q&A <draft>")
    out = tmp_path / "note.html"
    documents.convert_docx_to_html(src, out)
    page = out.read_text(encoding="utf-8")
    assert "<p>Q&amp;A &lt;draft&gt;</p>" in page
    assert "<!DOCTYPE html>" in page


@needs_libreoffice
def test_word_offers_pdf():
    assert "pdf" in default_registry().outputs_for("docx")


@needs_libreoffice
def test_presentation_offers_pdf():
    assert "pdf" in default_registry().outputs_for("pptx")


@needs_libreoffice
def test_word_to_pdf_through_app(tmp_path):
    txt = tmp_path / "letter.txt"
    txt.write_text("Dear team", encoding="utf-8")
    docx = tmp_path / "letter.docx"
    convert_document(txt, docx, target="docx")
    out = convert_file(default_registry(), LocalStore(tmp_path / "store"), docx, "pdf", tmp_path / "out", private=False)
    assert out.read_bytes()[:4] == b"%PDF"


@needs_libreoffice
def test_pdf_to_text(tmp_path):
    txt = tmp_path / "note.txt"
    txt.write_text("Hello converter", encoding="utf-8")
    pdf = tmp_path / "note.pdf"
    convert_document(txt, pdf, target="pdf")
    out = convert_file(default_registry(), LocalStore(tmp_path / "store"), pdf, "txt", tmp_path / "out", private=False)
    assert "Hello converter" in out.read_text(encoding="utf-8")


def test_scanned_pdf_gives_clear_message(tmp_path):
    scan = tmp_path / "scan.pdf"
    Image.new("RGB", (60, 60), (255, 255, 255)).save(scan)
    with pytest.raises(RuntimeError, match="no selectable text"):
        convert_file(default_registry(), LocalStore(tmp_path / "store"), scan, "txt", tmp_path / "out", private=False)


def make_text_pdf(path, lines):
    content = "BT /F1 14 Tf 40 740 Td " + " ".join(f"({line}) Tj 0 -22 Td" for line in lines) + " ET"
    stream = content.encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_at = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n"
    ).encode()
    path.write_bytes(bytes(out))
    return path


def test_text_pdf_to_text_without_libreoffice(tmp_path):
    pdf = make_text_pdf(tmp_path / "note.pdf", ["Hello converter", "Second line"])
    out = convert_file(default_registry(), LocalStore(tmp_path / "store"), pdf, "txt", tmp_path / "out", private=False)
    assert "Hello converter" in out.read_text(encoding="utf-8")


def test_text_pdf_to_word_without_libreoffice(tmp_path):
    pdf = make_text_pdf(tmp_path / "note.pdf", ["Hello Word", "Second line"])
    out = convert_file(default_registry(), LocalStore(tmp_path / "store"), pdf, "docx", tmp_path / "out", private=False)
    texts = [paragraph.text for paragraph in Document(str(out)).paragraphs]
    assert "Hello Word" in texts and "Second line" in texts


def test_text_pdf_to_html_and_markdown(tmp_path):
    pdf = make_text_pdf(tmp_path / "note.pdf", ["Q&A time"])
    store = LocalStore(tmp_path / "store")
    page = convert_file(default_registry(), store, pdf, "html", tmp_path / "out", private=False).read_text(encoding="utf-8")
    assert "<p>Q&amp;A time</p>" in page
    markdown = convert_file(default_registry(), store, pdf, "md", tmp_path / "out2", private=False).read_text(encoding="utf-8")
    assert "Q&A time" in markdown


def test_text_pdf_to_png_and_jpg_show_first_page(tmp_path):
    pdf = make_text_pdf(tmp_path / "note.pdf", ["Picture me"])
    store = LocalStore(tmp_path / "store")
    png = convert_file(default_registry(), store, pdf, "png", tmp_path / "out", private=False)
    jpg = convert_file(default_registry(), store, pdf, "jpg", tmp_path / "out2", private=False)
    with Image.open(png) as image:
        assert image.format == "PNG" and image.size[0] > 100
    with Image.open(jpg) as image:
        assert image.format == "JPEG"


def test_text_pdf_to_tiff_keeps_pages(tmp_path):
    pdf = make_text_pdf(tmp_path / "note.pdf", ["One page"])
    tiff = convert_file(default_registry(), LocalStore(tmp_path / "store"), pdf, "tiff", tmp_path / "out", private=False)
    with Image.open(tiff) as image:
        assert image.format == "TIFF"
        assert getattr(image, "n_frames", 1) == 1


def test_scanned_pdf_refuses_text_formats(tmp_path):
    scan = tmp_path / "scan.pdf"
    Image.new("RGB", (60, 60), (255, 255, 255)).save(scan)
    for target in ("txt", "docx", "html", "md"):
        with pytest.raises(RuntimeError, match="no selectable text"):
            convert_file(default_registry(), LocalStore(tmp_path / f"store-{target}"), scan, target, tmp_path / "out", private=False)
