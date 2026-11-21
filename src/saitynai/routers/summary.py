from fastapi import APIRouter, Depends, status, Request
from sqlalchemy import func, select
from ..database import get_db
from ..models.models import Collection, Post, Tag
from ..models.models import User
from ..security import require_admin
from sqlalchemy.orm import Session

from .http_responses import (
    FORBIDDEN_ERROR,
    SERVER_ERROR,
    UNAUTHORIZED_ERROR,
)

router = APIRouter(
    prefix="",
    tags=["Admin"],
)

@router.get(
    "/summary",
    status_code=status.HTTP_200_OK,
    responses={**UNAUTHORIZED_ERROR, **FORBIDDEN_ERROR, **SERVER_ERROR},
)
def get_summary_data(
    request: Request,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    collection_count = db.scalar(select(func.count()).select_from(Collection)) or 0
    post_count = db.scalar(select(func.count()).select_from(Post)) or 0
    tag_count = db.scalar(select(func.count()).select_from(Tag)) or 0

    top_collections = db.execute(
        select(Collection, func.count(Post.id).label("post_count"))
        .outerjoin(Post, Post.collection_id == Collection.id)
        .group_by(Collection.id)
        .order_by(func.count(Post.id).desc(), Collection.id.asc())
        .limit(5)
    ).all()

    return {
        "counts": {
            "collections": collection_count,
            "posts": post_count,
            "tags": tag_count,
        },
        "top_collections": [
            {
                "id": collection.id,
                "name": collection.name,
                "description": collection.description,
                "is_public": collection.is_public,
                "created_at": collection.created_at,
                "post_count": count,
            }
            for collection, count in top_collections
        ],
        "server_info": request.app.state.diagnostics.snapshot(),
    }
