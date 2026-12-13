import logging
import shlex
import subprocess
import tempfile
from enum import Enum
from pathlib import Path
from typing import Protocol

from app.core.config import settings

logger = logging.getLogger(__name__)


class ScanVerdict(str, Enum):
    CLEAN = "CLEAN"
    INFECTED = "INFECTED"


class DocumentScannerError(RuntimeError):
    pass


class DocumentScanner(Protocol):
    def scan(self, content: bytes, extension: str) -> ScanVerdict: ...


class CommandDocumentScanner:
    def __init__(self, command: str, timeout_seconds: int) -> None:
        self.command = shlex.split(command)
        if not self.command:
            raise ValueError("A document scanner command is required")
        self.timeout_seconds = timeout_seconds

    def scan(self, content: bytes, extension: str) -> ScanVerdict:
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="civicai-scan-",
                suffix=extension,
                delete=False,
            ) as temporary_file:
                temporary_file.write(content)
                temporary_path = Path(temporary_file.name)

            result = subprocess.run(
                [*self.command, str(temporary_path)],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=self.timeout_seconds,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise DocumentScannerError("Configured document scan failed") from exc
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except FileNotFoundError:
                    pass

        if result.returncode == 0:
            return ScanVerdict.CLEAN
        if result.returncode == 1:
            return ScanVerdict.INFECTED
        raise DocumentScannerError("Configured document scan failed")


def get_document_scanner() -> DocumentScanner | None:
    command = settings.DOCUMENT_SCANNER_COMMAND.strip()
    if not command:
        return None
    return CommandDocumentScanner(
        command,
        settings.DOCUMENT_SCANNER_TIMEOUT_SECONDS,
    )
