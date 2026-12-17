import html
import re
import shutil
import subprocess
import tempfile
from functools import partial
from pathlib import Path

import pypdfium2 as pdfium
from docx import Document
from PIL import Image
from pypdf import PdfReader

from fileconverter.process import run_process, short_error
from fileconverter.registry import Registry, Route

WORD_INPUTS = ["docx", "doc", "odt", "rtf"]
WORD_TARGETS = ["pdf", "docx", "odt", "rtf", "html"]
PRESENTATION_INPUTS = ["pptx", "ppt", "odp"]
PRESENTATION_TARGETS = ["pdf", "pptx", "ppt", "odp"]

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

LIBREOFFICE_PATHS = [
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
]


def find_libreoffice() -> str:
    for name in ("soffice", "libreoffice"):
        path = shutil.which(name)
        if path:
            return path
    for path in LIBREOFFICE_PATHS:
        if Path(path).exists():
            return path
    raise RuntimeError("LibreOffice was not found. Install LibreOffice to convert documents.")


def libreoffice_available() -> bool:
    try:
        find_libreoffice()
    except RuntimeError:
        return False
    return True


def convert_document(src: Path, dst: Path, *, target: str) -> None:
    soffice = find_libreoffice()
    src = Path(src)
    dst = Path(dst)
    with tempfile.TemporaryDirectory(dir=dst.parent) as work:
        work_dir = Path(work)
        outdir = work_dir / "out"
        outdir.mkdir()
        profile = work_dir / "profile"
        args = [
            soffice,
            f"-env:UserInstallation={profile.as_uri()}",
            "--headless",
            "--convert-to",
            target,
            "--outdir",
            str(outdir),
            str(src),
        ]
        result = run_process(args, timeout=600)
        produced = outdir / f"{src.stem}.{target}"
        if result.returncode != 0 or not produced.exists():
            raise RuntimeError(
                f"LibreOffice could not convert this file: {short_error(result.stderr + result.stdout)}"
            )
        shutil.move(str(produced), str(dst))


def docx_paragraphs(src: Path) -> list[str]:
    document = Document(str(src))
    lines = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            lines.append("\t".join(cell.text for cell in row.cells))
    return lines


def convert_docx_to_text(src: Path, dst: Path) -> None:
    Path(dst).write_text("\n".join(docx_paragraphs(Path(src))), encoding="utf-8")


def convert_docx_to_html(src: Path, dst: Path) -> None:
    body = "\n".join(
        f"<p>{html.escape(line) or '&nbsp;'}</p>" for line in docx_paragraphs(Path(src))
    )
    title = html.escape(Path(src).stem)
    page = (
        "<!DOCTYPE html>\n<html>\n<head>\n"
        f'<meta charset="utf-8">\n<title>{title}</title>\n'
        f"</head>\n<body>\n{body}\n</body>\n</html>\n"
    )
    Path(dst).write_text(page, encoding="utf-8")


def pdf_page_texts(src: Path) -> list[str]:
    reader = PdfReader(str(src))
    return [page.extract_text() or "" for page in reader.pages]


def pdf_text(src: Path) -> str:
    return "\n\n".join(pdf_page_texts(src))


CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean_text(text: str) -> str:
    return CONTROL_CHARS.sub("", text)


def require_text(pages: list[str]) -> list[str]:
    if not any(page.strip() for page in pages):
        raise RuntimeError(
            "This PDF has no selectable text. It may be a scanned image, which needs OCR."
        )
    return [clean_text(page) for page in pages]


def html_document(title: str, body: str) -> str:
    return (
        "<!DOCTYPE html>\n<html>\n<head>\n"
        f'<meta charset="utf-8">\n<title>{html.escape(title)}</title>\n'
        f"</head>\n<body>\n{body}\n</body>\n</html>\n"
    )


def convert_pdf_to_text(src: Path, dst: Path) -> None:
    pages = require_text(pdf_page_texts(Path(src)))
    Path(dst).write_text("\n\n".join(pages), encoding="utf-8")


def convert_pdf_to_markdown(src: Path, dst: Path) -> None:
    pages = require_text(pdf_page_texts(Path(src)))
    Path(dst).write_text("\n\n---\n\n".join(pages), encoding="utf-8")


def convert_pdf_to_docx(src: Path, dst: Path) -> None:
    pages = require_text(pdf_page_texts(Path(src)))
    document = Document()
    for index, page in enumerate(pages):
        if index:
            document.add_page_break()
        for line in page.splitlines():
            document.add_paragraph(line)
    document.save(str(dst))


def convert_pdf_to_html(src: Path, dst: Path) -> None:
    pages = require_text(pdf_page_texts(Path(src)))
    sections = [
        "\n".join(f"<p>{html.escape(line) or '&nbsp;'}</p>" for line in page.splitlines())
        for page in pages
    ]
    body = "\n<hr>\n".join(sections)
    Path(dst).write_text(html_document(Path(src).stem, body), encoding="utf-8")


def render_pdf_pages(src: Path, *, first_only: bool = False, scale: float = 2.0) -> list[Image.Image]:
    pdf = pdfium.PdfDocument(str(src))
    try:
        count = len(pdf)
        if count == 0:
            raise RuntimeError("This PDF has no pages.")
        indexes = [0] if first_only else range(count)
        images = []
        for index in indexes:
            page = pdf[index]
            try:
                images.append(page.render(scale=scale).to_pil().convert("RGB"))
            finally:
                page.close()
        return images
    finally:
        pdf.close()


def convert_pdf_to_image(src: Path, dst: Path, *, fmt: str) -> None:
    first = render_pdf_pages(Path(src), first_only=True)[0]
    first.save(str(dst), format=fmt)


def convert_pdf_to_tiff(src: Path, dst: Path) -> None:
    pages = render_pdf_pages(Path(src), scale=1.5)
    pages[0].save(str(dst), format="TIFF", save_all=True, append_images=pages[1:])


def register(registry: Registry) -> None:
    for target, convert in (("txt", convert_docx_to_text), ("html", convert_docx_to_html)):
        registry.register(
            Route(src_ext="docx", dst_ext=target, category="document", convert=convert)
        )

    if libreoffice_available():
        for inputs, targets in (
            (WORD_INPUTS, WORD_TARGETS),
            (PRESENTATION_INPUTS, PRESENTATION_TARGETS),
        ):
            for src in inputs:
                for target in targets:
                    if target == src:
                        continue
                    registry.register(
                        Route(
                            src_ext=src,
                            dst_ext=target,
                            category="document",
                            convert=partial(convert_document, target=target),
                        )
                    )

    for target, convert in (
        ("txt", convert_pdf_to_text),
        ("md", convert_pdf_to_markdown),
        ("docx", convert_pdf_to_docx),
        ("html", convert_pdf_to_html),
        ("png", partial(convert_pdf_to_image, fmt="PNG")),
        ("jpg", partial(convert_pdf_to_image, fmt="JPEG")),
        ("tiff", convert_pdf_to_tiff),
    ):
        registry.register(
            Route(src_ext="pdf", dst_ext=target, category="document", convert=convert)
        )
