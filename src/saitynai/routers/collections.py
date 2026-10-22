from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.exc import SQLAlchemyError
from ..schemas.collection import CollectionCreate, CollectionRead, CollectionUpdate
from ..models.models import Collection, User
from ..database import get_db
from sqlalchemy.orm import Session
from .http_responses import (
    NOT_FOUND_ERROR,
    SERVER_ERROR,
    VALIDATION_ERROR,
)

router = APIRouter(prefix="/collections", tags=["Collections"])

@router.post(
    "",
    response_model=CollectionRead,
    status_code=status.HTTP_201_CREATED,
    responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def create_collection(
    data: CollectionCreate,
    db: Session = Depends(get_db),
):
    user = db.get(User, 1)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    collection = Collection(
        user_id=1,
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


# READ ALL
@router.get(
    "",
    response_model=list[CollectionRead],
    status_code=status.HTTP_200_OK,
    responses={**VALIDATION_ERROR, **SERVER_ERROR},
)
def get_collections(
    user_id: int | None = Query(default=None, gt=0),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Collection)

    if user_id is not None:
        query = query.filter(Collection.user_id == user_id)

    return (
        query.order_by(Collection.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


# READ ONE
@router.get(
    "/{collection_id}",
    response_model=CollectionRead,
    status_code=status.HTTP_200_OK,
    responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def get_collection(
    collection_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    collection = db.get(Collection, collection_id)

    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")

    return collection


# UPDATE
@router.patch(
    "/{collection_id}",
    response_model=CollectionRead,
    status_code=status.HTTP_200_OK,
    responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def update_collection(
    collection_id: Annotated[int, Path(gt=0)],
    data: CollectionUpdate,
    db: Session = Depends(get_db),
):
    collection = db.get(Collection, collection_id)

    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")

    updates = data.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] is None:
        raise HTTPException(status_code=422, detail="Name cannot be null")

    for field, value in updates.items():
        setattr(collection, field, value)

    try:
        db.commit()
        db.refresh(collection)
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not update collection") from error

    return collection


# DELETE
@router.delete(
    "/{collection_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def delete_collection(
    collection_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    collection = db.get(Collection, collection_id)

    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")

    db.delete(collection)
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not delete collection") from error
