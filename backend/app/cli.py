import argparse
import getpass
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import ROOT, Settings
from .db import make_engine
from .demo import DEMO_OWNER, demo_settings, seed
from .maintenance import backup, cleanup_uploads, restore
from .models import User
from .schemas import DriverCreate
from .security import hasher


def migrate(engine):
    config = Config(str(ROOT / "backend/alembic.ini"))
    with engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


def main():
    parser = argparse.ArgumentParser(prog="fleetops")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("migrate")
    owner = sub.add_parser("create-owner")
    owner.add_argument("username")
    owner.add_argument("--name", default="车队管理员")
    demo = sub.add_parser("seed-demo")
    demo.add_argument("--dir", type=Path, default=ROOT / "data/demo")
    snapshot = sub.add_parser("backup")
    snapshot.add_argument("archive", type=Path)
    recovery = sub.add_parser("restore")
    recovery.add_argument("archive", type=Path)
    recovery.add_argument("destination", type=Path)
    cleanup = sub.add_parser("cleanup-uploads")
    cleanup.add_argument("--older-than-hours", type=int, default=24)
    args = parser.parse_args()
    if args.command == "restore":
        print(restore(args.archive, args.destination))
        return
    settings = Settings()
    if args.command == "backup":
        print(backup(settings, args.archive))
        return
    if args.command == "cleanup-uploads":
        if args.older_than_hours < 1:
            parser.error("Use a staged-file retention of at least one hour")
        print(cleanup_uploads(settings, args.older_than_hours))
        return
    if args.command == "seed-demo":
        if settings.environment == "production":
            parser.error("Demo data is disabled in production")
        demo_config = demo_settings(args.dir.resolve())
        if demo_config.db_path == settings.db_path or (
            demo_config.upload_path.is_relative_to(settings.upload_path)
            or settings.upload_path.is_relative_to(demo_config.upload_path)
        ):
            parser.error("Demo database and uploads must be separate from the configured installation")
        engine = make_engine(demo_config.db_path)
        try:
            migrate(engine)
            print("Demo initialized." if seed(demo_config, engine) else "Demo already initialized.")
            print(f"Database: {demo_config.db_path}\nUploads: {demo_config.upload_path}")
        finally:
            engine.dispose()
        return
    engine = make_engine(settings.db_path)
    if args.command == "migrate":
        migrate(engine)
        print("Database is up to date.")
        return
    password = getpass.getpass("Owner password: ")
    if password != getpass.getpass("Repeat password: "):
        parser.error("Passwords differ")
    identity = DriverCreate(username=args.username, password=password, name=args.name, phone="000000")
    if identity.username == DEMO_OWNER:
        parser.error("This username is reserved for isolated demo data")
    with Session(engine) as db:
        db.connection().exec_driver_sql("BEGIN IMMEDIATE")
        if db.scalar(select(User.id).where(User.role == "owner")) is not None:
            parser.error("An owner account already exists")
        db.add(User(username=identity.username, name=identity.name, role="owner", password_hash=hasher.hash(password)))
        db.commit()
    print("Owner created.")


if __name__ == "__main__":
    main()
