from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

from ..config import settings

UPLOAD_URL_PREFIX = "/uploads"
UPLOAD_DIR = settings.IMAGE_STORAGE_DIR.expanduser().resolve()
MAX_IMAGE_SIZE = 10 * 1024 * 1024

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


async def save_image(image: UploadFile) -> str:
    try:
        contents = await image.read(MAX_IMAGE_SIZE + 1)
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail="Could not read uploaded image",
        ) from error

    if len(contents) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image exceeds the 10 MB limit",
        )

    if contents.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = "png"
    elif contents.startswith(b"\xff\xd8\xff"):
        extension = "jpg"
    elif contents.startswith((b"GIF87a", b"GIF89a")):
        extension = "gif"
    elif contents.startswith(b"RIFF") and contents[8:12] == b"WEBP":
        extension = "webp"
    else:
        raise HTTPException(
            status_code=415,
            detail="Upload must be a PNG, JPEG, GIF, or WebP image",
        )

    filename = f"{uuid4().hex}.{extension}"
    image_file = UPLOAD_DIR / filename

    try:
        image_file.write_bytes(contents)
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail="Could not store uploaded image",
        ) from error

    return f"{UPLOAD_URL_PREFIX}/{filename}"


def delete_image(image_path: str | None) -> None:
    if not image_path:
        return

    # Only delete files belonging to this image store.
    prefix = f"{UPLOAD_URL_PREFIX}/"
    if not image_path.startswith(prefix):
        return

    filename = image_path[len(prefix):]

    # Prevent paths such as ../other-file from being deleted.
    if not filename or Path(filename).name != filename:
        return

    try:
        (UPLOAD_DIR / filename).unlink(missing_ok=True)
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail="Could not remove stored image",
        ) from error