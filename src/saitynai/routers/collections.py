from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError
from ..schemas.collection import CollectionCreate, CollectionRead, CollectionUpdate
from ..models.models import Collection, Post, PostTags, Tag, User
from ..database import get_db
from ..schemas.tag import TagRead
from sqlalchemy.orm import Session
from ..security import (
    ensure_collection_read_access,
    ensure_collection_write_access,
    get_optional_authenticated_user,
    require_authenticated_user,
)
from .http_responses import (
    FORBIDDEN_ERROR,
    NOT_FOUND_ERROR,
    SERVER_ERROR,
    UNAUTHORIZED_ERROR,
    VALIDATION_ERROR,
)

router = APIRouter(prefix="/collections", tags=["Collections"])


@router.get(
    "/{collection_id}/tags",
    response_model=list[TagRead],
    status_code=status.HTTP_200_OK,
    responses={**FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_collection_tags(
    collection_id: Annotated[int, Path(gt=0)],
    user: User | None = Depends(get_optional_authenticated_user),
    db: Session = Depends(get_db),
):
    collection = db.get(Collection, collection_id)
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")

    ensure_collection_read_access(collection, user)
    query = (
        select(Tag)
        .join(PostTags, PostTags.tag_id == Tag.id)
        .join(Post, Post.id == PostTags.post_id)
        .where(Post.collection_id == collection_id)
        .distinct()
        .order_by(Tag.name)
    )
    return db.scalars(query).all()

@router.post(
    "",
    response_model=CollectionRead,
    status_code=status.HTTP_201_CREATED,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def create_collection(
    data: CollectionCreate,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
):
    
    collection = Collection(
        user_id=user.id,
        name=data.name,
        description=data.description,
        is_public=data.is_public,
    )

    db.add(collection)
    try:
        db.commit()
        db.refresh(collection)
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not create collection") from error

    return collection


@router.get(
    "",
    response_model=list[CollectionRead],
    status_code=status.HTTP_200_OK,
    responses={**UNAUTHORIZED_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_collections(
    user_id: int | None = Query(default=None, gt=0),
    name: str | None = Query(default=None, min_length=1),
    is_public: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    user: User | None = Depends(get_optional_authenticated_user),
    db: Session = Depends(get_db),
):
    query = db.query(Collection)
    if user is None:
        query = query.filter(Collection.is_public == 1)
    elif user.role != "admin":
        query = query.filter(
            or_(Collection.is_public == 1, Collection.user_id == user.id)
        )
    if user_id is not None:
        query = query.filter(Collection.user_id == user_id)
    if name is not None:
        query = query.filter(Collection.name.ilike(f"%{name}%"))
    if is_public is not None:
        query = query.filter(Collection.is_public == is_public)

    return (
        query.order_by(Collection.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get(
    "/{collection_id}",
    response_model=CollectionRead,
    status_code=status.HTTP_200_OK,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_collection(
    collection_id: Annotated[int, Path(gt=0)],
    user: User | None = Depends(get_optional_authenticated_user),
    db: Session = Depends(get_db),
):
    collection = db.get(Collection, collection_id)

    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")

    ensure_collection_read_access(collection, user)
    return collection


@router.put(
    "/{collection_id}",
    response_model=CollectionRead,
    status_code=status.HTTP_200_OK,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def replace_collection(
    collection_id: Annotated[int, Path(gt=0)],
    data: CollectionUpdate,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
):
    collection = db.get(Collection, collection_id)

    if collection is None:
        raise HTTPException(
            status_code=404,
            detail="Collection not found",
        )

    ensure_collection_write_access(collection, user)
    collection.name = data.name
    collection.description = data.description
    collection.is_public = data.is_public

    try:
        db.commit()
        db.refresh(collection)
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not replace collection",
        ) from error

    return collection


@router.delete(
    "/{collection_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def delete_collection(
    collection_id: Annotated[int, Path(gt=0)],
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
):
    collection = db.get(Collection, collection_id)

    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")

    ensure_collection_write_access(collection, user)
    db.delete(collection)
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not delete collection") from error
