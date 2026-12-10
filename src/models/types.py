"""Column types shared by the models.

Production runs on PostgreSQL, where JSON columns are JSONB. The test suite
runs on in-memory SQLite, which has no JSONB, so the same column falls back
to SQLAlchemy's generic JSON type there.
"""
from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB as _PG_JSONB

JSONB = JSON().with_variant(_PG_JSONB(), "postgresql")
