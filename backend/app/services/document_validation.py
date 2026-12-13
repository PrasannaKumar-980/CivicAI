from fastapi import HTTPException, status

ALLOWED_FILE_TYPES = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
}


def validate_document_upload(
    filename: str | None,
    content_type: str | None,
    content: bytes,
) -> tuple[str, str]:
    if (
        not filename
        or len(filename) > 255
        or "/" in filename
        or "\\" in filename
        or any(ord(character) < 32 for character in filename)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document filename",
        )

    extension = filename.rsplit(".", 1)[-1].lower()
    extension = f".{extension}" if "." in filename else ""
    expected_type = ALLOWED_FILE_TYPES.get(extension)
    if expected_type is None or content_type != expected_type[0]:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only matching PDF, PNG, and JPEG documents are supported",
        )
    if not content.startswith(expected_type[1]):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Document content does not match its declared file type",
        )
    return extension, expected_type[0]
