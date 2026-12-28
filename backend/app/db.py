import os
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Resolved from this file, so the terminal's folder does not matter
DATA = Path(os.getenv("VENDORFLOW_DATA") or Path(__file__).resolve().parents[1] / "data")
UPLOADS = DATA / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

engine = create_engine(f"sqlite:///{DATA / 'vendorflow.db'}",
                       connect_args={"check_same_thread": False}, hide_parameters=True)
event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
Session = sessionmaker(engine)


class Base(DeclarativeBase):
    pass
