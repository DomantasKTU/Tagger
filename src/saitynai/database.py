from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from .models.models import Base

from .config import settings

database_url = make_url(settings.DATABASE_URL)
if (
    database_url.get_backend_name() == "sqlite"
    and database_url.database not in (None, "", ":memory:")
):
    Path(database_url.database).expanduser().resolve().parent.mkdir(
        parents=True,
        exist_ok=True,
    )

engine = create_engine(
    database_url,
    connect_args=(
        {"check_same_thread": False}
        if database_url.get_backend_name() == "sqlite"
        else {}
    ),
)


@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
    autocommit=False,
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    Base.metadata.create_all(bind=engine)
