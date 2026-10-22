from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import Collection, Post, PostTags, Tag
from ..schemas.tag import (
    PostTagCreate,
    PostTagRead,
    PostTagUpdate,
    TagCreate,
    TagRead,
)
from .http_responses import (
    BAD_REQUEST_ERROR,
    CONFLICT_ERROR,
    NOT_FOUND_ERROR,
    SERVER_ERROR,
    VALIDATION_ERROR,
)

router = APIRouter(tags=["Tags"])
tag_catalog_router = APIRouter(prefix="/tags", tags=["Tags"])
post_tags_router = APIRouter(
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
) -> tuple[int, int]:
    association = db.execute(
        select(PostTags.c.post_id, PostTags.c.tag_id).where(
            PostTags.c.post_id == post_id,
            PostTags.c.tag_id == tag_id,
        )
    ).first()
    if association is None:
        raise HTTPException(status_code=404, detail="Tag association not found")
    return association


@tag_catalog_router.get(
    "",
    response_model=list[TagRead],
    status_code=status.HTTP_200_OK,
    responses={**SERVER_ERROR},
)
def get_tags(db: Session = Depends(get_db)):
    return db.scalars(select(Tag).order_by(Tag.name)).all()


@tag_catalog_router.post(
    "",
    response_model=TagRead,
    status_code=status.HTTP_201_CREATED,
    responses={**CONFLICT_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def create_tag(data: TagCreate, db: Session = Depends(get_db)):
    tag = Tag(name=data.name)
    db.add(tag)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Tag already exists") from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not create tag") from error
    db.refresh(tag)
    return tag


@post_tags_router.get(
    "",
    response_model=list[TagRead],
    status_code=status.HTTP_200_OK,
    responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_post_tags(
    col_id: Annotated[int, Path(gt=0)],
    post_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    post = _get_post(db, col_id, post_id)
    return sorted(post.tags, key=lambda tag: tag.name)


@post_tags_router.post(
    "",
    response_model=PostTagRead,
    status_code=status.HTTP_201_CREATED,
    responses={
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
    db: Session = Depends(get_db),
):
    post = _get_post(db, col_id, post_id)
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
    return {"post_id": post_id, "tag_id": tag.id}


@post_tags_router.get(
    "/{tag_id}",
    response_model=TagRead,
    status_code=status.HTTP_200_OK,
    responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_post_tag(
    col_id: Annotated[int, Path(gt=0)],
    post_id: Annotated[int, Path(gt=0)],
    tag_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    _get_post(db, col_id, post_id)
    _get_association(db, post_id, tag_id)
    return _get_tag(db, tag_id)


@post_tags_router.put(
    "/{tag_id}",
    response_model=PostTagRead,
    status_code=status.HTTP_200_OK,
    responses={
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
    db: Session = Depends(get_db),
):
    post = _get_post(db, col_id, post_id)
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
    return {"post_id": post_id, "tag_id": replacement_tag.id}


@post_tags_router.delete(
    "/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def delete_post_tag(
    col_id: Annotated[int, Path(gt=0)],
    post_id: Annotated[int, Path(gt=0)],
    tag_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    post = _get_post(db, col_id, post_id)
    tag = _get_tag(db, tag_id)
    if not any(existing.id == tag.id for existing in post.tags):
        raise HTTPException(status_code=404, detail="Tag association not found")

    post.tags.remove(tag)
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not remove tag association") from error