"""Conexão com o banco de dados via SQLAlchemy (ORM)."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Classe base de todos os modelos (cada modelo vira uma tabela)."""


_settings = get_settings()
_connect_args = {"check_same_thread": False} if _settings.database_url.startswith("sqlite") else {}

engine = create_engine(_settings.database_url, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Abre uma sessão do banco para cada requisição e fecha ao final."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
