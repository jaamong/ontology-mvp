"""OntologyObject — 모든 Object Type의 추상 베이스."""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """SQLAlchemy 2.0 declarative base."""
    pass
