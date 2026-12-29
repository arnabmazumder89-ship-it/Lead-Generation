"""Tests run on a throwaway `radar_test` database, rebuilt from the migrations."""
import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.core.config import settings  # noqa: E402

_url = make_url(settings.DATABASE_URL).set(database="radar_test")
settings.DATABASE_URL = _url.render_as_string(hide_password=False)
settings.WORKER_ENABLED = False
settings.DISCOVERY_ENABLED = True


@pytest.fixture(scope="session")
def database():
    admin = create_engine(_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text("DROP DATABASE IF EXISTS radar_test WITH (FORCE)"))
        conn.execute(text("CREATE DATABASE radar_test"))
    from alembic import command
    from alembic.config import Config
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    command.upgrade(cfg, "head")
    command.check(cfg)  # models and migrations agree
    import setup_database
    setup_database.create_owner("owner@example.com", "correct horse battery")


@pytest.fixture
def db(database):
    from app.database.session import SessionLocal
    from app.models import Base
    with SessionLocal() as session:
        yield session
        session.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            if table.name not in ("users", "candidate_profiles"):
                session.execute(table.delete())
        session.execute(text("UPDATE candidate_profiles SET display_name='', max_hours_per_week=10, "
                             "full_time_allowed=false, outside_work_approved=false"))
        session.commit()


@pytest.fixture
def anon(db):
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app, headers={"X-Radar": "1"}) as client:
        yield client


@pytest.fixture
def client(anon):
    r = anon.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": "correct horse battery"})
    assert r.status_code == 200, r.text
    return anon


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Only Postgres on this machine may be reached. Any other connection fails the test."""
    real = socket.socket.connect

    def connect(self, address):
        if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1", "localhost"):
            raise AssertionError(f"test tried to reach {address}")
        return real(self, address)
    monkeypatch.setattr(socket.socket, "connect", connect)
