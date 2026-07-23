"""
Database initialization script.

Creates the PostgreSQL schema from the SQLAlchemy models and seeds the default
tenant and demo users. Safe to re-run: table creation is checkfirst, seeding is
idempotent, and index creation uses IF NOT EXISTS.

    python setup_database.py            # create schema + seed
    python setup_database.py --drop     # drop everything first (destructive)

This replaced a hand-written CREATE TABLE script that emitted SQLite-only DDL
(INTEGER PRIMARY KEY AUTOINCREMENT, BOOLEAN DEFAULT 1). The models are now the
single source of truth for the schema, so the two can no longer drift apart.
"""
import argparse
import sys

from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError

from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.database.init_db import init_db
from app import models  # noqa: F401  -- registers every table on Base.metadata


# Composite and lookup indexes that the model definitions don't declare.
# Single-column indexes already covered by index=True on the model are omitted.
EXTRA_INDEXES = [
    ("idx_leads_tenant_status", "leads", "tenant_id, status"),
    ("idx_leads_source", "leads", "source"),
    ("idx_leads_created_at", "leads", "created_at"),
    ("idx_activities_lead_created", "activities", "lead_id, created_at"),
    ("idx_activities_type", "activities", "activity_type"),
    ("idx_scrapers_tenant", "scrapers", "tenant_id"),
    ("idx_scrapers_active", "scrapers", "is_active"),
    ("idx_scraper_runs_scraper", "scraper_runs", "scraper_id"),
    ("idx_scraper_runs_status", "scraper_runs", "status"),
]


def describe_target() -> str:
    """Render the connection target without leaking the password."""
    url = engine.url
    return f"{url.drivername}://{url.username}@{url.host}:{url.port}/{url.database}"


def create_indexes() -> None:
    """Create the extra indexes.

    Each statement runs on its own connection in autocommit. On Postgres a
    failed statement poisons the surrounding transaction, so a single shared
    transaction would turn one bad index into a cascade of
    "current transaction is aborted" errors for every index after it.
    """
    for name, table, columns in EXTRA_INDEXES:
        sql = f"CREATE INDEX IF NOT EXISTS {name} ON {table} ({columns})"
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            try:
                conn.execute(text(sql))
                print(f"  index {name}")
            except Exception as exc:  # noqa: BLE001 - report and keep going
                print(f"  SKIPPED {name}: {exc.__class__.__name__}: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--drop",
        action="store_true",
        help="drop all tables before creating them (destroys all data)",
    )
    args = parser.parse_args()

    print(f"Target: {describe_target()}")

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError as exc:
        print("\nCould not connect to the database.")
        print(f"  {exc.orig}")
        print("\nIs Postgres running? From the repo root:")
        print("  docker compose up -d postgres")
        print(f"\nCurrent DATABASE_URL resolves to: {describe_target()}")
        return 1

    if args.drop:
        confirm = input("Drop ALL tables and data? Type 'yes' to confirm: ")
        if confirm.strip().lower() != "yes":
            print("Aborted.")
            return 1
        print("\nDropping tables...")
        Base.metadata.drop_all(bind=engine)
        print("  dropped")

    print("\nCreating schema...")
    Base.metadata.create_all(bind=engine)
    tables = sorted(inspect(engine).get_table_names())
    print(f"  {len(tables)} tables: {', '.join(tables)}")

    print("\nCreating indexes...")
    create_indexes()

    print("\nSeeding...")
    db = SessionLocal()
    try:
        init_db(db)
        print("  default tenant + demo users ready")
    finally:
        db.close()

    print("\nDone. Start the API with: uvicorn app.main:app --reload")
    return 0


if __name__ == "__main__":
    sys.exit(main())
