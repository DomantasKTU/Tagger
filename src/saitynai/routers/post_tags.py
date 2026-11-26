from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import Collection, Post, PostTags, Tag, User
from ..security import (
    ensure_collection_read_access,
    ensure_collection_write_access,
    get_optional_authenticated_user,
    require_authenticated_user,
)
from ..schemas.post_tag import (
    PostTagCreate,
    PostTagRead,
    PostTagUpdate,
)
from ..schemas.tag import TagRead
from .http_responses import (
    BAD_REQUEST_ERROR,
    CONFLICT_ERROR,
    FORBIDDEN_ERROR,
    NOT_FOUND_ERROR,
    SERVER_ERROR,
    UNAUTHORIZED_ERROR,
    VALIDATION_ERROR,
)

router = APIRouter(
    prefix="/collections/{col_id}/posts/{post_id}/tags",
    tags=["Post tags"],
)


def _get_post(db: Session, col_id: int, post_id: int) -> Post:
    collection = db.get(Collection, col_id)
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")

    post = db.scalar(
        select(Post).where(Post.id == post_id, Post.collection_id == col_id)
    )
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


def _get_tag(db: Session, tag_id: int) -> Tag:
    tag = db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(status_code=404, detail="Tag not found")
    return tag


def _get_association(
    db: Session, post_id: int, tag_id: int
) -> PostTags:
    association = db.scalar(
        select(PostTags).where(
            PostTags.post_id == post_id,
            PostTags.tag_id == tag_id,
        )
    )
    if association is None:
        raise HTTPException(status_code=404, detail="Tag association not found")
    return association


@router.get(
    "",
    response_model=list[TagRead],
    status_code=status.HTTP_200_OK,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_post_tags(
    col_id: Annotated[int, Path(gt=0)],
    post_id: Annotated[int, Path(gt=0)],
    name: str | None = Query(default=None, min_length=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    user: User | None = Depends(get_optional_authenticated_user),
    db: Session = Depends(get_db),
):
    _get_post(db, col_id, post_id)
    ensure_collection_read_access(db.get(Collection, col_id), user)
    query = select(Tag).join(PostTags, PostTags.tag_id == Tag.id).where(
        PostTags.post_id == post_id
    )
    if name is not None:
        query = query.where(Tag.name.ilike(f"%{name}%"))
    return db.scalars(
        query.order_by(Tag.name).offset(skip).limit(limit)
    ).all()


@router.post(
    "",
    response_model=PostTagRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        **UNAUTHORIZED_ERROR,
        **FORBIDDEN_ERROR,
        **NOT_FOUND_ERROR,
        **CONFLICT_ERROR,
        **VALIDATION_ERROR,
        **SERVER_ERROR,
    },
)
def create_post_tag(
    col_id: Annotated[int, Path(gt=0)],
    post_id: Annotated[int, Path(gt=0)],
    data: PostTagCreate,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
):
    post = _get_post(db, col_id, post_id)
    ensure_collection_write_access(db.get(Collection, col_id), user)
    tag = _get_tag(db, data.tag_id)
    if any(existing.id == tag.id for existing in post.tags):
        raise HTTPException(status_code=409, detail="Tag is already associated with post")

    post.tags.append(tag)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="Tag is already associated with post"
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not associate tag") from error
    return _get_association(db, post_id, tag.id)


@router.get(
    "/{tag_id}",
    response_model=PostTagRead,
    status_code=status.HTTP_200_OK,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_post_tag(
    col_id: Annotated[int, Path(gt=0)],
    post_id: Annotated[int, Path(gt=0)],
    tag_id: Annotated[int, Path(gt=0)],
    user: User | None = Depends(get_optional_authenticated_user),
    db: Session = Depends(get_db),
):
    _get_post(db, col_id, post_id)
    ensure_collection_read_access(db.get(Collection, col_id), user)
    return _get_association(db, post_id, tag_id)


@router.put(
    "/{tag_id}",
    response_model=PostTagRead,
    status_code=status.HTTP_200_OK,
    responses={
        **UNAUTHORIZED_ERROR,
        **FORBIDDEN_ERROR,
        **BAD_REQUEST_ERROR,
        **NOT_FOUND_ERROR,
        **CONFLICT_ERROR,
        **VALIDATION_ERROR,
        **SERVER_ERROR,
    },
)
def update_post_tag(
    col_id: Annotated[int, Path(gt=0)],
    post_id: Annotated[int, Path(gt=0)],
    tag_id: Annotated[int, Path(gt=0)],
    data: PostTagUpdate,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
):
    post = _get_post(db, col_id, post_id)
    ensure_collection_write_access(db.get(Collection, col_id), user)
    _get_association(db, post_id, tag_id)
    if data.post_id != post_id:
        raise HTTPException(status_code=400, detail="Post ID does not match URL")
    replacement_tag = _get_tag(db, data.tag_id)
    current_tag = _get_tag(db, tag_id)
    if replacement_tag.id != current_tag.id and any(
        existing.id == replacement_tag.id for existing in post.tags
    ):
        raise HTTPException(
            status_code=409, detail="Replacement tag is already associated with post"
        )

    post.tags.remove(current_tag)
    post.tags.append(replacement_tag)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="Replacement tag is already associated with post"
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not update tag association") from error
    return _get_association(db, post_id, replacement_tag.id)


@router.delete(
    "/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def delete_post_tag(
    col_id: Annotated[int, Path(gt=0)],
    post_id: Annotated[int, Path(gt=0)],
    tag_id: Annotated[int, Path(gt=0)],
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
):
    post = _get_post(db, col_id, post_id)
    ensure_collection_write_access(db.get(Collection, col_id), user)
    tag = _get_tag(db, tag_id)
    if not any(existing.id == tag.id for existing in post.tags):
        raise HTTPException(status_code=404, detail="Tag association not found")

    post.tags.remove(tag)
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not remove tag association") from error