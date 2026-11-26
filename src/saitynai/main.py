from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import settings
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

app.include_router(collections.router, prefix="/api")
app.include_router(posts.router, prefix="/api")
app.include_router(tags.router, prefix="/api")
app.include_router(post_tags.router, prefix="/api")


frontend_dist = settings.FRONTEND_DIST_DIR.expanduser().resolve()
if frontend_dist.is_dir():
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path == "api" or full_path.startswith(("api/", "uploads/")):
            raise HTTPException(status_code=404, detail="Not found")

        requested_file = (frontend_dist / full_path).resolve()
        if (
            frontend_dist not in requested_file.parents
            and requested_file != frontend_dist
        ):
            raise HTTPException(status_code=404, detail="Not found")
        if requested_file.is_file():
            return FileResponse(requested_file)
        return FileResponse(frontend_dist / "index.html")
