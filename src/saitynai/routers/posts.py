from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path as PathParameter, Query, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import Collection, Post
from ..schemas.post import PostCreate, PostRead
from .http_responses import (
	NOT_FOUND_ERROR,
	PAYLOAD_TOO_LARGE_ERROR,
	SERVER_ERROR,
	UNSUPPORTED_MEDIA_ERROR,
	VALIDATION_ERROR,
)

router = APIRouter(prefix="/collections/{col_id}/posts", tags=["Posts"])
UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_IMAGE_SIZE = 10 * 1024 * 1024


def _get_collection(db: Session, col_id: int) -> Collection:
	collection = db.get(Collection, col_id)
	if collection is None:
		raise HTTPException(status_code=404, detail="Collection not found")
	return collection


def _get_post(db: Session, col_id: int, post_id: int) -> Post:
	post = (
		db.query(Post)
		.filter(Post.id == post_id, Post.collection_id == col_id)
		.first()
	)
	if post is None:
		raise HTTPException(status_code=404, detail="Post not found")
	return post


def _post_form(
	title: Annotated[str | None, Form()] = None,
	description: Annotated[str | None, Form()] = None,
) -> PostCreate:
	return PostCreate(title=title, description=description)


async def _save_image(image: UploadFile) -> str:
	try:
		contents = await image.read(MAX_IMAGE_SIZE + 1)
	except OSError as error:
		raise HTTPException(status_code=500, detail="Could not read uploaded image") from error
	if len(contents) > MAX_IMAGE_SIZE:
		raise HTTPException(status_code=413, detail="Image exceeds the 10 MB limit")

	if contents.startswith(b"\x89PNG\r\n\x1a\n"):
		extension = "png"
	elif contents.startswith(b"\xff\xd8\xff"):
		extension = "jpg"
	elif contents.startswith((b"GIF87a", b"GIF89a")):
		extension = "gif"
	elif contents.startswith(b"RIFF") and contents[8:12] == b"WEBP":
		extension = "webp"
	else:
		raise HTTPException(status_code=415, detail="Upload must be a PNG, JPEG, GIF, or WebP image")

	filename = f"{uuid4().hex}.{extension}"
	try:
		(UPLOAD_DIR / filename).write_bytes(contents)
	except OSError as error:
		raise HTTPException(status_code=500, detail="Could not store uploaded image") from error
	return f"/uploads/{filename}"


def _delete_image(image_path: str | None) -> None:
	if image_path is None or not image_path.startswith("/uploads/"):
		return

	filename = Path(image_path).name
	if filename:
		try:
			(UPLOAD_DIR / filename).unlink(missing_ok=True)
		except OSError as error:
			raise HTTPException(status_code=500, detail="Could not remove stored image") from error


@router.get(
	"",
	response_model=list[PostRead],
	status_code=status.HTTP_200_OK,
	responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_posts(
	col_id: Annotated[int, PathParameter(gt=0)],
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=50, ge=1, le=100),
	db: Session = Depends(get_db),
):
	_get_collection(db, col_id)
	return (
		db.query(Post)
		.filter(Post.collection_id == col_id)
		.order_by(Post.id.desc())
		.offset(skip)
		.limit(limit)
		.all()
	)


@router.post(
	"",
	response_model=PostRead,
	status_code=status.HTTP_201_CREATED,
	responses={
		**NOT_FOUND_ERROR,
		**PAYLOAD_TOO_LARGE_ERROR,
		**UNSUPPORTED_MEDIA_ERROR,
		**VALIDATION_ERROR,
		**SERVER_ERROR,
	},
)
async def create_post(
	col_id: Annotated[int, PathParameter(gt=0)],
	data: Annotated[PostCreate, Depends(_post_form)],
	image: Annotated[UploadFile, File()],
	db: Session = Depends(get_db),
):
	collection = _get_collection(db, col_id)
	image_path = await _save_image(image)

	post = Post(
		user_id=collection.user_id,
		collection_id=col_id,
		title=data.title,
		description=data.description,
		image_path=image_path,
	)
	db.add(post)
	try:
		db.commit()
		db.refresh(post)
	except SQLAlchemyError as error:
		db.rollback()
		_delete_image(image_path)
		raise HTTPException(status_code=500, detail="Could not create post") from error
	return post


@router.get(
	"/{post_id}",
	response_model=PostRead,
	status_code=status.HTTP_200_OK,
	responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_post(
	col_id: Annotated[int, PathParameter(gt=0)],
	post_id: Annotated[int, PathParameter(gt=0)],
	db: Session = Depends(get_db),
):
	_get_collection(db, col_id)
	return _get_post(db, col_id, post_id)


@router.put(
	"/{post_id}",
	response_model=PostRead,
	status_code=status.HTTP_200_OK,
	responses={
		**NOT_FOUND_ERROR,
		**PAYLOAD_TOO_LARGE_ERROR,
		**UNSUPPORTED_MEDIA_ERROR,
		**VALIDATION_ERROR,
		**SERVER_ERROR,
	},
)
async def update_post(
	col_id: Annotated[int, PathParameter(gt=0)],
	post_id: Annotated[int, PathParameter(gt=0)],
	data: Annotated[PostCreate, Depends(_post_form)],
	image: Annotated[UploadFile | None, File()] = None,
	db: Session = Depends(get_db),
):
	_get_collection(db, col_id)
	post = _get_post(db, col_id, post_id)
	new_image_path = await _save_image(image) if image is not None else None
	old_image_path = post.image_path

	post.title = data.title
	post.description = data.description
	if new_image_path is not None:
		post.image_path = new_image_path

	try:
		db.commit()
		db.refresh(post)
	except SQLAlchemyError as error:
		db.rollback()
		_delete_image(new_image_path)
		raise HTTPException(status_code=500, detail="Could not update post") from error
	if new_image_path is not None:
		_delete_image(old_image_path)
	return post


@router.delete(
	"/{post_id}",
	status_code=status.HTTP_204_NO_CONTENT,
	responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def delete_post(
	col_id: Annotated[int, PathParameter(gt=0)],
	post_id: Annotated[int, PathParameter(gt=0)],
	db: Session = Depends(get_db),
):
	_get_collection(db, col_id)
	post = _get_post(db, col_id, post_id)
	image_path = post.image_path
	db.delete(post)
	try:
		db.commit()
	except SQLAlchemyError as error:
		db.rollback()
		raise HTTPException(status_code=500, detail="Could not delete post") from error
	_delete_image(image_path)
