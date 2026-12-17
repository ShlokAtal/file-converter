from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

Converter = Callable[[Path, Path], None]


class UnsupportedConversion(LookupError):
    pass


def normalize_ext(ext: str) -> str:
    return ext.strip().lstrip(".").lower()


@dataclass(frozen=True)
class Route:
    src_ext: str
    dst_ext: str
    category: str
    convert: Converter


class Registry:
    def __init__(self) -> None:
        self._routes: dict[tuple[str, str], Route] = {}

    def register(self, route: Route) -> None:
        key = (normalize_ext(route.src_ext), normalize_ext(route.dst_ext))
        self._routes[key] = route

    def find(self, src_ext: str, dst_ext: str) -> Route:
        key = (normalize_ext(src_ext), normalize_ext(dst_ext))
        if key not in self._routes:
            raise UnsupportedConversion(f"No converter for {key[0]} to {key[1]} yet.")
        return self._routes[key]

    def outputs_for(self, src_ext: str) -> list[str]:
        src = normalize_ext(src_ext)
        return sorted(dst for (s, dst) in self._routes if s == src)

    def input_formats(self) -> list[str]:
        return sorted({src for (src, _) in self._routes})


def default_registry() -> Registry:
    from fileconverter.handlers import data, documents, images, media

    registry = Registry()
    images.register(registry)
    data.register(registry)
    documents.register(registry)
    media.register(registry)
    return registry