"""
Database setup: run the Alembic migrations, then seed.

    python setup_database.py            # migrate to head + seed
    python setup_database.py --drop     # tear the schema down first (destructive)
    python setup_database.py --drop --yes   # no prompt, for scripted/CI use

Safe to re-run: `upgrade head` is a no-op once current, and seeding is
idempotent.

The migrations under alembic/versions are the single source of truth for the
schema. This script does not call create_all(), so there is no second path that
could build a subtly different database.
"""
import argparse
import sys

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError

from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.database.init_db import init_db
from app import models  # noqa: F401  -- registers every table on Base.metadata

ALEMBIC_INI = "alembic.ini"


def describe_target() -> str:
    """Render the connection target without leaking the password."""
    url = engine.url
    return f"{url.drivername}://{url.username}@{url.host}:{url.port}/{url.database}"


def alembic_config() -> Config:
    cfg = Config(ALEMBIC_INI)
    # env.py reads the URL from app.core.config; keep them in lockstep even if
    # this script is invoked from somewhere unexpected.
    cfg.set_main_option("sqlalchemy.url", str(engine.url).replace("%", "%%"))
    return cfg


def enum_type_names() -> list[str]:
    """Native ENUM type names used by the models, read off the metadata.

    Derived rather than hardcoded so it stays correct as models change.
    """
    names = set()
    for table in Base.metadata.tables.values():
        for column in table.columns:
            name = getattr(column.type, "name", None)
            if name and hasattr(column.type, "enums"):
                names.add(name)
    return sorted(names)


def teardown() -> None:
    """Remove every object this app owns, whatever state the database is in.

    Deliberately not `alembic downgrade base`: that only works if the database
    was built by Alembic in the first place. A database created by the older
    create_all() path has the tables but no alembic_version row, so a downgrade
    is a silent no-op and the subsequent upgrade dies on `type ... already
    exists`. Dropping the objects directly handles both cases.
    """
    Base.metadata.drop_all(bind=engine)
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        for name in enum_type_names():
            conn.execute(text(f"DROP TYPE IF EXISTS {name} CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--drop",
        action="store_true",
        help="downgrade to base before migrating (destroys all data)",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="skip the --drop confirmation prompt",
    )
    parser.add_argument(
        "--stamp",
        action="store_true",
        help="adopt an existing pre-Alembic schema: mark it as up to date "
             "without running migrations (use only if it already matches head)",
    )
    args = parser.parse_args()

    print(f"Target: {describe_target()}")

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError as exc:
        print("\nCould not connect to the database.")
        print(f"  {exc.orig}")
        print("\nIs Postgres running? Either start your local service, or from")
        print("the repo root: docker compose up -d")
        print(f"\nCurrent DATABASE_URL resolves to: {describe_target()}")
        return 1

    cfg = alembic_config()

    if args.drop:
        if not args.yes:
            confirm = input("Drop ALL tables and data? Type 'yes' to confirm: ")
            if confirm.strip().lower() != "yes":
                print("Aborted.")
                return 1
        print("\nRemoving existing schema...")
        teardown()
        print("  schema removed")

    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    unmanaged = existing and "alembic_version" not in existing

    if unmanaged and not args.stamp:
        print("\nThis database has tables but no alembic_version, so it predates")
        print("the migrations and cannot be upgraded safely. Either:")
        print("  python setup_database.py --drop     # rebuild from scratch")
        print("  python setup_database.py --stamp    # if it already matches head")
        return 1

    if args.stamp:
        print("\nStamping as up to date (no DDL run)...")
        command.stamp(cfg, "head")
    else:
        print("\nRunning migrations...")
        command.upgrade(cfg, "head")
    tables = sorted(t for t in inspect(engine).get_table_names() if t != "alembic_version")
    print(f"  {len(tables)} tables: {', '.join(tables)}")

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
