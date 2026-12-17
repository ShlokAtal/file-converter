from __future__ import annotations

import hashlib
import shutil
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    sha256        TEXT PRIMARY KEY,
    original_name TEXT NOT NULL,
    stored_path   TEXT NOT NULL,
    size_bytes    INTEGER NOT NULL,
    imported_at   TEXT NOT NULL
)
"""


@dataclass(frozen=True)
class ImportedFile:
    path: Path
    stored: bool


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class LocalStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.files_dir = self.root / "files"
        self.temp_dir = self.root / "tmp"
        self.db_path = self.root / "index.sqlite3"
        self.files_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self._query(SCHEMA)

    def _query(self, sql: str, params: tuple = ()) -> list[tuple]:
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            return conn.execute(sql, params).fetchall()

    def import_file(self, src: Path, *, private: bool) -> ImportedFile:
        src = Path(src)
        if private:
            return ImportedFile(path=src, stored=False)
        digest = sha256_of(src)
        stored_path = self.files_dir / f"{digest}{src.suffix.lower()}"
        if not stored_path.exists():
            shutil.copy2(src, stored_path)
        self._query(
            "INSERT OR IGNORE INTO files VALUES (?, ?, ?, ?, ?)",
            (
                digest,
                src.name,
                str(stored_path),
                stored_path.stat().st_size,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        return ImportedFile(path=stored_path, stored=True)

    def list_files(self) -> list[tuple[str, str, int]]:
        return self._query(
            "SELECT sha256, original_name, size_bytes FROM files ORDER BY imported_at"
        )

    def delete_file(self, sha256: str) -> None:
        for (stored_path,) in self._query(
            "SELECT stored_path FROM files WHERE sha256 = ?", (sha256,)
        ):
            Path(stored_path).unlink(missing_ok=True)
        self._query("DELETE FROM files WHERE sha256 = ?", (sha256,))

    def size_bytes(self) -> int:
        return sum(path.stat().st_size for path in self.files_dir.iterdir() if path.is_file())

    def wipe(self) -> None:
        shutil.rmtree(self.files_dir, ignore_errors=True)
        self.files_dir.mkdir(parents=True, exist_ok=True)
        self._query("DELETE FROM files")