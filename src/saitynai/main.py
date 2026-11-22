from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import create_tables
from .routers import auth, collections, images, summary, posts, tags, post_tags, status, users

from .middleware.diagnostics import (
    RequestDiagnostics,
    RequestDiagnosticsMiddleware,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()

    yield


app = FastAPI(lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

diagnostics = RequestDiagnostics()
app.state.diagnostics = diagnostics

app.add_middleware(
    RequestDiagnosticsMiddleware,
    metrics=diagnostics,
)



app.include_router(status.router, prefix="/api")
app.include_router(images.router)
app.include_router(summary.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")

app.include_router(collections.router, prefix="/api")
app.include_router(posts.router, prefix="/api")
app.include_router(tags.router, prefix="/api")
app.include_router(post_tags.router, prefix="/api")
#app.include_router(users.router, prefix="/api")
