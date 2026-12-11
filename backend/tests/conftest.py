import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://app:app@localhost:5432/app_test")
os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "cle-de-test-suffisamment-longue-pour-hs256"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.database import Base, SessionLocal, engine
from app.core.models import User
from app.core.security import hash_password
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean():
    yield
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    from app.api.routes import auth

    auth._attempts.clear()


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


PASSWORD = "motdepasse-solide"


@pytest.fixture
def make_user(db):
    def _make(email: str, name: str | None = None, superadmin: bool = False) -> User:
        user = User(
            email=email,
            name=name or email.split("@")[0],
            password_hash=hash_password(PASSWORD),
            is_superadmin=superadmin,
        )
        db.add(user)
        db.commit()
        return user

    return _make


@pytest.fixture
def login():
    def _login(email: str) -> TestClient:
        client = TestClient(app)
        r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert r.status_code == 200, r.text
        return client

    return _login
