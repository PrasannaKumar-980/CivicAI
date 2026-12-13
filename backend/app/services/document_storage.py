import os
import re
from pathlib import Path
from typing import BinaryIO, Protocol

from app.core.config import settings

_STORAGE_KEY_PATTERN = re.compile(r"^[0-9a-f]{32}\.(?:pdf|png|jpg|jpeg)$")


class DocumentStorage(Protocol):
    def save(self, storage_key: str, content: bytes) -> None: ...

    def open(self, storage_key: str) -> BinaryIO: ...

    def delete(self, storage_key: str) -> None: ...


class LocalDocumentStorage:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        os.chmod(self.root, 0o700)

    def _path(self, storage_key: str) -> Path:
        if not _STORAGE_KEY_PATTERN.fullmatch(storage_key):
            raise ValueError("Invalid server-generated storage key")
        path = (self.root / storage_key).resolve()
        if path.parent != self.root:
            raise ValueError("Storage key resolves outside the private directory")
        return path

    def save(self, storage_key: str, content: bytes) -> None:
        path = self._path(storage_key)
        created = False
        try:
            with path.open("xb") as document_file:
                created = True
                document_file.write(content)
            os.chmod(path, 0o600)
        except OSError:
            if created:
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
            raise

    def open(self, storage_key: str) -> BinaryIO:
        return self._path(storage_key).open("rb")

    def delete(self, storage_key: str) -> None:
        path = self._path(storage_key)
        try:
            path.unlink()
        except FileNotFoundError:
            return


def get_document_storage() -> DocumentStorage:
    return LocalDocumentStorage(settings.DOCUMENT_STORAGE_PATH)
