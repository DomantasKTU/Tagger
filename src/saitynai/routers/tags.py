from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import Tag
from ..models.models import User
from ..security import require_admin
from ..schemas.tag import TagCreate, TagRead
from .http_responses import (
    CONFLICT_ERROR,
    FORBIDDEN_ERROR,
    SERVER_ERROR,
    UNAUTHORIZED_ERROR,
    VALIDATION_ERROR,
)


router = APIRouter(prefix="/tags", tags=["Tags"])

@router.get(
    "",
    response_model=list[TagRead],
    status_code=status.HTTP_200_OK,
    responses={**VALIDATION_ERROR, **SERVER_ERROR},
)
def get_tags(
    name: str | None = Query(default=None, min_length=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = select(Tag)
    if name is not None:
        query = query.where(Tag.name.ilike(f"%{name}%"))
    return db.scalars(query.order_by(Tag.name).offset(skip).limit(limit)).all()


@router.post(
    "",
    response_model=TagRead,
    status_code=status.HTTP_201_CREATED,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **CONFLICT_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def create_tag(
    data: TagCreate,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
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