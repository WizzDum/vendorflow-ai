import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATA = Path(os.getenv("VENDORFLOW_DATA") or Path(__file__).resolve().parents[1] / "data")
DATA.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        hide_parameters=True,
    )
else:
    engine = create_engine(
        f"sqlite:///{DATA / 'vendorflow.db'}",
        connect_args={"check_same_thread": False},
        hide_parameters=True,
    )

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

UPLOADS = DATA / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

Session = sessionmaker(engine)


class Base(DeclarativeBase):
    pass
