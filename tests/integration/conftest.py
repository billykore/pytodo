"""Shared fixtures: an app on a temporary SQLite file with a cheap password hasher."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from pytodo.adapters.persistence.user_repository import SqlAlchemyUserRepository
from pytodo.adapters.security.scrypt_hasher import ScryptPasswordHasher
from pytodo.app import create_app
from pytodo.domain.user import User


@pytest.fixture
def db_url(tmp_path) -> str:
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def hasher() -> ScryptPasswordHasher:
    return ScryptPasswordHasher(n=2**4)


@pytest.fixture
def app(db_url, tmp_path, hasher):
    # No web app: results must not depend on whether the frontend has been built.
    return create_app(db_url, web_dir=tmp_path / "no-web", password_hasher=hasher)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_user(app, db_url, hasher):
    """Store an account directly, bypassing sign-up. ``app`` ensures the tables exist."""
    engine = create_engine(db_url)
    users = SqlAlchemyUserRepository(sessionmaker(engine, expire_on_commit=False))

    def make(email="ana@example.com", password="correct horse", name="Ana") -> User:
        return users.add(User.register(name, email, hasher.hash(password)))

    yield make
    engine.dispose()
