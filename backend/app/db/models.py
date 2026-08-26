"""SQLAlchemy ORM models.

Domain tables are added in later phases. Import models here so Alembic
can discover metadata.
"""

from app.db.base import Base

__all__ = ["Base"]
