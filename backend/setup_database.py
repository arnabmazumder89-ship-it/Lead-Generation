"""Create the database, run the migrations, and create your owner account.

    python setup_database.py

Safe to run again. It never deletes anything.
"""
import getpass

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import OperationalError

from app.core.security import get_password_hash
from app.database.session import SessionLocal, engine
from app.models import Profile, User


def ensure_database() -> None:
    name = engine.url.database
    admin = create_engine(engine.url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        if not conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": name}):
            conn.execute(text(f'CREATE DATABASE "{name}"'))
            print(f"Created database '{name}'.")
    admin.dispose()


def migrate() -> None:
    tables = inspect(engine).get_table_names()
    if "leads" in tables:
        raise SystemExit(f"'{engine.url.database}' belongs to the old lead-generation app and was left alone.\n"
                         "Point DATABASE_URL in backend/.env at a new database name, such as 'radar'.")
    command.upgrade(Config("alembic.ini"), "head")


def create_owner(email: str, password: str) -> None:
    if not 12 <= len(password.encode()) <= 72:
        raise SystemExit("The password must be 12 to 72 characters.")
    with SessionLocal() as db:
        user = User(email=email.strip().lower(), password_hash=get_password_hash(password))
        db.add(user)
        db.flush()
        db.add(Profile(user_id=user.id))
        db.commit()


def main() -> None:
    try:
        ensure_database()
    except OperationalError as exc:
        raise SystemExit(f"Could not connect to Postgres at {engine.url.host}:{engine.url.port}.\n{exc.orig}")
    migrate()
    print("Schema is up to date.")
    with SessionLocal() as db:
        if db.scalar(select(User.id)):
            return
    try:
        email = input("Your email: ")
    except EOFError:
        print("\nNo owner account yet. Run this again in a terminal to create one.")
        return
    password = getpass.getpass("Choose a password (12+ characters): ")
    if password != getpass.getpass("Repeat it: "):
        raise SystemExit("The passwords did not match. Nothing was created.")
    create_owner(email, password)
    print("Owner account created.")


if __name__ == "__main__":
    main()
