import os
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from .models import Base

ROOT = Path(__file__).resolve().parents[1]


def make_engine(url=None):
    url = url or os.environ.get("PHARMATRACE_DB", f"sqlite:///{ROOT / 'pharmatrace.db'}")
    engine = create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {})
    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(dbapi_connection, _):
            dbapi_connection.execute("PRAGMA foreign_keys=ON")
    return engine


engine = make_engine()
Session = sessionmaker(engine, expire_on_commit=False)


def initialize(target=engine):
    Base.metadata.create_all(target)
