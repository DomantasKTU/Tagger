from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import Collection, Post, User
from ..security import ensure_collection_read_access, get_optional_authenticated_user
from ..services.images import UPLOAD_DIR, UPLOAD_URL_PREFIX
from .http_responses import (
    FORBIDDEN_ERROR,
    NOT_FOUND_ERROR,
    SERVER_ERROR,
    UNAUTHORIZED_ERROR,
    VALIDATION_ERROR,
)


router = APIRouter()


@router.get(
    f"{UPLOAD_URL_PREFIX}/{{filename}}",
    include_in_schema=False,
    responses={
        **UNAUTHORIZED_ERROR,
        **FORBIDDEN_ERROR,
        **NOT_FOUND_ERROR,
        **VALIDATION_ERROR,
        **SERVER_ERROR,
    },
)
def get_uploaded_image(
    filename: str,
    user: User | None = Depends(get_optional_authenticated_user),
    db: Session = Depends(get_db),
):
    if not filename or Path(filename).name != filename:
        raise HTTPException(status_code=404, detail="Image not found")

    image_path = f"{UPLOAD_URL_PREFIX}/{filename}"
    collections = db.scalars(
        select(Collection)
        .join(Post, Post.collection_id == Collection.id)
        .where(Post.image_path == image_path)
    ).all()
    if not collections:
        raise HTTPException(status_code=404, detail="Image not found")

    can_view = any(
        collection.is_public
        or (
            user is not None
            and (user.role == "admin" or user.id == collection.user_id)
        )
        for collection in collections
    )
    if not can_view:
        ensure_collection_read_access(collections[0], user)

    image_file = UPLOAD_DIR / filename
    if not image_file.is_file():
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(image_file)