"""Shared column types."""
from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

# JSONB on Postgres: binary storage, and it can carry a GIN index for
# containment queries. Falls back to plain JSON on any other dialect so the
# models stay portable.
#
# none_as_null: without it, a Python None is written as the JSON value 'null'
# rather than SQL NULL, so `WHERE extra_data IS NULL` misses those rows.
JSONType = JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")
