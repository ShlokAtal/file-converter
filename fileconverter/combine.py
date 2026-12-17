from __future__ import annotations

import io
import shutil
import tempfile
from pathlib import Path

from PIL import Image
from pypdf import PdfReader, PdfWriter

from fileconverter.handlers.data import READERS, WRITERS
from fileconverter.handlers.documents import docx_paragraphs, pdf_text
from fileconverter.jobs import unique_path
from fileconverter.registry import normalize_ext
from fileconverter.store import LocalStore

MAX_FILES = 20

IMAGE_EXTS = ["png", "jpg", "jpeg", "webp", "bmp", "gif", "tif", "tiff"]

COMBINE_TARGETS = {
    **{ext: {"pdf"} for ext in IMAGE_EXTS},
    "pdf": {"pdf", "txt"},
    "docx": {"txt"},
    "csv": {"csv", "json", "xlsx"},
    "json": {"csv", "json", "xlsx"},
    "xlsx": {"csv", "json", "xlsx"},
}


def combine_targets(exts: list[str]) -> list[str]:
    normalized = [normalize_ext(ext) for ext in exts]
    if not normalized or any(ext not in COMBINE_TARGETS for ext in normalized):
        return []
    return sorted(set.intersection(*(COMBINE_TARGETS[ext] for ext in normalized)))


def image_as_rgb(img: Image.Image) -> Image.Image:
    if img.mode in ("RGB", "L"):
        return img.copy()
    rgba = img.convert("RGBA")
    flat = Image.new("RGB", rgba.size, (255, 255, 255))
    flat.paste(rgba, mask=rgba.getchannel("A"))
    return flat


def combine_to_pdf(items: list[tuple[str, Path]], dst: Path) -> None:
    writer = PdfWriter()
    for ext, path in items:
        if ext == "pdf":
            writer.append(PdfReader(str(path)))
            continue
        buffer = io.BytesIO()
        with Image.open(path) as img:
            image_as_rgb(img).save(buffer, format="PDF")
        buffer.seek(0)
        writer.append(PdfReader(buffer))
    writer.write(str(dst))


def combine_to_text(items: list[tuple[str, Path]], dst: Path) -> None:
    parts = []
    for ext, path in items:
        if ext == "docx":
            parts.append("\n".join(docx_paragraphs(path)))
        else:
            parts.append(pdf_text(path))
    Path(dst).write_text("\n\n".join(parts), encoding="utf-8")


def combine_tables(items: list[tuple[str, Path]], dst: Path, target: str) -> None:
    rows: list[dict] = []
    for ext, path in items:
        rows.extend(READERS[ext](path))
    WRITERS[target](rows, Path(dst))


def run_combine(items: list[tuple[str, Path]], target: str, dst: Path) -> None:
    if target == "pdf":
        combine_to_pdf(items, dst)
    elif target == "txt":
        combine_to_text(items, dst)
    else:
        combine_tables(items, dst, target)


def combine_files(
    store: LocalStore,
    srcs: list[Path],
    dst_ext: str,
    out_dir: Path,
    *,
    private: bool,
) -> Path:
    srcs = [Path(src) for src in srcs]
    if not 2 <= len(srcs) <= MAX_FILES:
        raise ValueError(f"Choose between 2 and {MAX_FILES} files to combine.")
    dst_ext = normalize_ext(dst_ext)
    exts = [normalize_ext(src.suffix) for src in srcs]
    if dst_ext not in combine_targets(exts):
        raise ValueError(f"These files cannot be combined into one .{dst_ext} file.")

    items = []
    for src, ext in zip(srcs, exts):
        imported = store.import_file(src, private=private)
        items.append((ext, imported.path))

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=store.temp_dir) as tmp:
        work_file = Path(tmp) / f"combined.{dst_ext}"
        run_combine(items, dst_ext, work_file)
        final = unique_path(out_dir / f"Combined.{dst_ext}")
        shutil.move(str(work_file), str(final))
    return final
