import shutil
import tempfile
from pathlib import Path

from fileconverter.registry import Registry, normalize_ext
from fileconverter.store import LocalStore


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    counter = 1
    while True:
        candidate = path.with_name(f"{path.stem} ({counter}){path.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def convert_file(
    registry: Registry,
    store: LocalStore,
    src: Path,
    dst_ext: str,
    out_dir: Path,
    *,
    private: bool,
) -> Path:
    src = Path(src)
    out_dir = Path(out_dir)
    dst_ext = normalize_ext(dst_ext)
    route = registry.find(src.suffix, dst_ext)
    imported = store.import_file(src, private=private)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=store.temp_dir) as tmp:
        work_file = Path(tmp) / f"output.{dst_ext}"
        route.convert(imported.path, work_file)
        final = unique_path(out_dir / f"{src.stem}.{dst_ext}")
        shutil.move(str(work_file), str(final))
    return final
