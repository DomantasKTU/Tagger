from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path as PathParameter, Query, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import Collection, Post
from ..models.models import User
from ..security import (
	ensure_collection_read_access,
	ensure_collection_write_access,
	get_optional_authenticated_user,
	require_authenticated_user,
)
from ..schemas.post import PostCreate, PostRead, PostUpdate
from ..services.images import delete_image, save_image
from .http_responses import (
	FORBIDDEN_ERROR,
	NOT_FOUND_ERROR,
	PAYLOAD_TOO_LARGE_ERROR,
	SERVER_ERROR,
	UNAUTHORIZED_ERROR,
	UNSUPPORTED_MEDIA_ERROR,
	VALIDATION_ERROR,
)

router = APIRouter(prefix="/collections/{col_id}/posts", tags=["Posts"])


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

def _patch_form(
    title: Annotated[str | None, Form()] = None,
    description: Annotated[str | None, Form()] = None,
) -> PostUpdate:
    return PostUpdate(title=title, description=description)

@router.get(
	"",
	response_model=list[PostRead],
	status_code=status.HTTP_200_OK,
	responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_posts(
	col_id: Annotated[int, PathParameter(gt=0)],
	title: str | None = Query(default=None, min_length=1),
	tag_id: int | None = Query(default=None, gt=0),
	skip: int = Query(default=0, ge=0),
	limit: int = Query(default=50, ge=1, le=100),
	user: User | None = Depends(get_optional_authenticated_user),
	db: Session = Depends(get_db),
):
	collection = _get_collection(db, col_id)
	ensure_collection_read_access(collection, user)
	query = db.query(Post).filter(Post.collection_id == col_id)
	if title is not None:
		query = query.filter(Post.title.ilike(f"%{title}%"))
	if tag_id is not None:
		query = query.filter(Post.tags.any(id=tag_id))
	return query.order_by(Post.id.desc()).offset(skip).limit(limit).all()


@router.post(
	"",
	response_model=PostRead,
	status_code=status.HTTP_201_CREATED,
	responses={
		**UNAUTHORIZED_ERROR,
		**FORBIDDEN_ERROR,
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
	user: User = Depends(require_authenticated_user),
	db: Session = Depends(get_db),
):
	collection = _get_collection(db, col_id)
	ensure_collection_write_access(collection, user)
	image_path = await save_image(image)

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
		delete_image(image_path)
		raise HTTPException(status_code=500, detail="Could not create post") from error
	return post


@router.get(
	"/{post_id}",
	response_model=PostRead,
	status_code=status.HTTP_200_OK,
responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_post(
	col_id: Annotated[int, PathParameter(gt=0)],
	post_id: Annotated[int, PathParameter(gt=0)],
	user: User | None = Depends(get_optional_authenticated_user),
	db: Session = Depends(get_db),
):
	collection = _get_collection(db, col_id)
	ensure_collection_read_access(collection, user)
	return _get_post(db, col_id, post_id)


@router.patch(
    "/{post_id}",
    response_model=PostRead,
    status_code=status.HTTP_200_OK,
    responses={
		**UNAUTHORIZED_ERROR,
		**FORBIDDEN_ERROR,
        **NOT_FOUND_ERROR,
        **VALIDATION_ERROR,
        **SERVER_ERROR,
    },
)
async def update_post(
    col_id: Annotated[int, PathParameter(gt=0)],
    post_id: Annotated[int, PathParameter(gt=0)],
    data: Annotated[PostUpdate, Depends(_post_form)],
	image: Annotated[UploadFile | None, File()] = None,
	user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
):
    collection = _get_collection(db, col_id)
    ensure_collection_write_access(collection, user)
    post = _get_post(db, col_id, post_id)

    updates = data.model_dump(exclude_unset=True)

    if "title" in updates:
        post.title = updates["title"]

    if "description" in updates:
        post.description = updates["description"]

    if image is not None:
        raise HTTPException(status_code=422,detail="Changing image is not supported. Create a new post.")

    try:
        db.commit()
        db.refresh(post)
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not update post",
        ) from error

    return post


@router.delete(
	"/{post_id}",
	status_code=status.HTTP_204_NO_CONTENT,
	responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def delete_post(
	col_id: Annotated[int, PathParameter(gt=0)],
	post_id: Annotated[int, PathParameter(gt=0)],
	user: User = Depends(require_authenticated_user),
	db: Session = Depends(get_db),
):
	collection = _get_collection(db, col_id)
	ensure_collection_write_access(collection, user)
	post = _get_post(db, col_id, post_id)
	image_path = post.image_path
	db.delete(post)
	try:
		db.commit()
	except SQLAlchemyError as error:
		db.rollback()
		raise HTTPException(status_code=500, detail="Could not delete post") from error
	delete_image(image_path)
