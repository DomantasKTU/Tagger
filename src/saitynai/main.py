from contextlib import asynccontextmanager

from fastapi import FastAPI, APIRouter, Depends, HTTPException, Query, status, middleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .database import create_tables, get_db, SessionLocal
from .routers import collections, summary, posts, tags, post_tags, status
from .services.images import UPLOAD_DIR, UPLOAD_URL_PREFIX

from .models.models import User

from .middleware.diagnostics import (
    RequestDiagnostics,
    RequestDiagnosticsMiddleware,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()

    yield


app = FastAPI(lifespan=lifespan)
app.mount(UPLOAD_URL_PREFIX, StaticFiles(directory=UPLOAD_DIR), name="uploads")

diagnostics = RequestDiagnostics()
app.state.diagnostics = diagnostics

app.add_middleware(
    RequestDiagnosticsMiddleware,
    metrics=diagnostics,
)

app.include_router(status.router, prefix="/api")
app.include_router(summary.router, prefix="/api")

app.include_router(collections.router, prefix="/api")
app.include_router(posts.router, prefix="/api")
app.include_router(tags.router, prefix="/api")
app.include_router(post_tags.router, prefix="/api")
#app.include_router(users.router, prefix="/api")
