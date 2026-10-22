from contextlib import asynccontextmanager

from fastapi import FastAPI, APIRouter, Depends, HTTPException, Query, status
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .database import create_tables, get_db, SessionLocal
from .routers import collections, posts, tags

from .models.models import User

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()

    with SessionLocal() as db:
        if db.get(User, 1) is None:
            db.add(User(id=1, username="Test", password_hash="10", role="user"))
            db.commit()

    yield


app = FastAPI(lifespan=lifespan)
app.mount("/uploads", StaticFiles(directory=posts.UPLOAD_DIR), name="uploads")

app.include_router(collections.router, prefix="/api")
app.include_router(posts.router, prefix="/api")
app.include_router(tags.tag_catalog_router, prefix="/api")
app.include_router(tags.post_tags_router, prefix="/api")
#app.include_router(users.router, prefix="/api")

'''
@router.get("/dashboard")
def dashboard():
    return {"message": "API is running"}
'''