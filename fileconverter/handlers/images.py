from __future__ import annotations

import shutil
from functools import partial
from pathlib import Path

from PIL import Image

from fileconverter.registry import Registry, Route

OUTPUT_FORMATS = {
    "png": "PNG",
    "jpg": "JPEG",
    "webp": "WEBP",
    "bmp": "BMP",
    "gif": "GIF",
    "tiff": "TIFF",
}

INPUT_ALIASES = {"jpeg": "jpg", "tif": "tiff"}


def convert_image(src: Path, dst: Path, pil_format: str) -> None:
    with Image.open(src) as img:
        img.load()
        if pil_format == "JPEG" and img.mode not in ("RGB", "L"):
            rgba = img.convert("RGBA")
            flat = Image.new("RGB", rgba.size, (255, 255, 255))
            flat.paste(rgba, mask=rgba.getchannel("A"))
            img = flat
        img.save(dst, format=pil_format)


# Same format, different extension: the file is copied, so no quality is lost.
SAME_FORMAT_NAMES = [("jpeg", "jpg"), ("jpg", "jpeg"), ("tif", "tiff"), ("tiff", "tif")]


def copy_image_file(src: Path, dst: Path) -> None:
    shutil.copyfile(src, dst)


def register(registry: Registry) -> None:
    sources = {**{ext: ext for ext in OUTPUT_FORMATS}, **INPUT_ALIASES}
    for src_ext, canonical in sources.items():
        for dst_ext, pil_format in OUTPUT_FORMATS.items():
            if dst_ext == canonical:
                continue
            registry.register(
                Route(
                    src_ext=src_ext,
                    dst_ext=dst_ext,
                    category="image",
                    convert=partial(convert_image, pil_format=pil_format),
                )
            )
    for src_ext, dst_ext in SAME_FORMAT_NAMES:
        registry.register(
            Route(src_ext=src_ext, dst_ext=dst_ext, category="image", convert=copy_image_file)
        )
