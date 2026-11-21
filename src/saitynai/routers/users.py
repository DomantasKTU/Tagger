from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import RefreshToken, User
from ..schemas.user import UserCreate, UserRead, UserUpdate
from ..security import require_admin
from ..services.auth import hash_password
from .http_responses import (
    CONFLICT_ERROR,
    FORBIDDEN_ERROR,
    NOT_FOUND_ERROR,
    SERVER_ERROR,
    UNAUTHORIZED_ERROR,
    VALIDATION_ERROR,
)


router = APIRouter(prefix="/users", tags=["Users"])

@router.get(
    "",
    response_model=list[UserRead],
    responses={
        **UNAUTHORIZED_ERROR,
        **FORBIDDEN_ERROR,
        **VALIDATION_ERROR,
        **SERVER_ERROR,
    },
)
def get_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(User).order_by(User.username).offset(skip).limit(limit)
    ).all()


@router.get(
    "/{username}",
    response_model=UserRead,
    responses={**NOT_FOUND_ERROR, **SERVER_ERROR},
)
def get_user(username: str, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch(
    "/{username}",
    response_model=UserRead,
    responses={
        **UNAUTHORIZED_ERROR,
        **FORBIDDEN_ERROR,
        **NOT_FOUND_ERROR,
        **CONFLICT_ERROR,
        **VALIDATION_ERROR,
        **SERVER_ERROR,
    },
)
def update_user(
    username: str,
    data: UserUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one field must be provided")

    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if "username" in changes:
        user.username = changes["username"]
    if "password" in changes:
        user.password_hash = hash_password(changes["password"])
    if "role" in changes:
        user.role = changes["role"]

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username is already registered") from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not update user") from error
    return user


@router.delete(
    "/{username}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED_ERROR,
        **FORBIDDEN_ERROR,
        **NOT_FOUND_ERROR,
        **SERVER_ERROR,
    },
)
def delete_user(
    username: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    db.execute(delete(RefreshToken).where(RefreshToken.user_id == user.id))
    db.delete(user)
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not delete user") from error