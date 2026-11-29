import hashlib
import json
import os
import re
import shutil
import sqlite3
from contextlib import closing
from datetime import timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import now
from .db import make_engine
from .models import Attachment
from .storage import LocalStorageService

FILE_PATH = re.compile(r"(expenses|incomes)/[0-9a-f-]{36}\.(jpg|png|webp)")
STORAGE_FILE = re.compile(r"(expenses|incomes)/[0-9a-f-]{36}\.(jpg|png|webp|tmp)")


def digest(file):
    return hashlib.file_digest(file, "sha256").hexdigest()


def attachment_paths(connection):
    return {row[0] for row in connection.execute("SELECT path FROM attachments")}


def backup(settings, destination: Path):
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not settings.db_path.is_file():
        raise ValueError("Database file does not exist")
    if destination.exists():
        raise ValueError("Backup destination already exists")
    storage = LocalStorageService(settings.upload_path)
    with TemporaryDirectory(dir=destination.parent, prefix=".fleetops-backup-") as temp:
        working = Path(temp)
        db_snapshot = working / "fleetops.db"
        archive = working / "snapshot.zip"
        with closing(sqlite3.connect(settings.db_path, timeout=60)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            with closing(sqlite3.connect(settings.db_path)) as source, closing(sqlite3.connect(db_snapshot)) as copied:
                source.backup(copied)
                attachments = attachment_paths(copied)
            manifest = {}
            with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
                entries = {"db/fleetops.db": db_snapshot}
                for relative in sorted(attachments):
                    if not FILE_PATH.fullmatch(relative):
                        raise ValueError(f"Invalid attachment metadata: {relative}")
                    entries[f"uploads/{relative}"] = storage.resolve(relative)
                for name, path in entries.items():
                    with path.open("rb") as file:
                        manifest[name] = digest(file)
                    bundle.write(path, name)
                bundle.writestr("manifest.json", json.dumps({"version": 1, "sha256": manifest}, sort_keys=True))
        archive.chmod(0o600)
        os.link(archive, destination)
    return destination


def restore(archive, destination: Path):
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise ValueError("Restore destination already exists; use a new directory")
    working = destination.with_name(f".{destination.name}-restore-{uuid4().hex}")
    working.mkdir(mode=0o700)
    try:
        with ZipFile(archive) as bundle:
            files = bundle.namelist()
            manifest_raw = bundle.getinfo("manifest.json")
            if manifest_raw.file_size > 25_000_000 or len(files) != len(set(files)):
                raise ValueError("Invalid backup archive")
            manifest = json.loads(bundle.read(manifest_raw))
            if manifest.get("version") != 1 or not isinstance(manifest.get("sha256"), dict):
                raise ValueError("Unsupported backup manifest")
            checksums = manifest["sha256"]
            if set(files) != {*checksums, "manifest.json"} or "db/fleetops.db" not in checksums:
                raise ValueError("Backup manifest does not match files")
            for name, expected in checksums.items():
                if name != "db/fleetops.db" and (not name.startswith("uploads/") or not FILE_PATH.fullmatch(name[8:])):
                    raise ValueError("Invalid backup member path")
                path = working / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(name) as source, path.open("xb") as target:
                    shutil.copyfileobj(source, target)
                with path.open("rb") as file:
                    if digest(file) != expected:
                        raise ValueError(f"Backup checksum mismatch: {name}")
        with closing(sqlite3.connect(working / "db/fleetops.db")) as db:
            if db.execute("PRAGMA quick_check").fetchall() != [("ok",)] or db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Restored database failed integrity checks")
            expected_uploads = {f"uploads/{relative}" for relative in attachment_paths(db)}
            if expected_uploads != set(checksums) - {"db/fleetops.db"}:
                raise ValueError("Backup files do not match database attachment metadata")
        (working / "uploads").mkdir(exist_ok=True)
        # Verify again before moving the restored directory into place.
        if destination.exists():
            raise ValueError("Restore destination already exists")
        working.rename(destination)
    finally:
        if working.exists():
            shutil.rmtree(working)
    return destination


def cleanup_uploads(settings, hours=24):
    storage = LocalStorageService(settings.upload_path)
    engine = make_engine(settings.db_path)
    cutoff = now() - timedelta(hours=hours)
    try:
        with Session(engine) as db:
            db.connection().exec_driver_sql("BEGIN IMMEDIATE")
            staged = db.scalars(select(Attachment).where(Attachment.expense_id.is_(None), Attachment.income_id.is_(None),
                                                         Attachment.created_at < cutoff)).all()
            for row in staged:
                db.delete(row)
            db.flush()
            tracked = set(db.scalars(select(Attachment.path)).all())
            candidates = []
            for folder in ("expenses", "incomes"):
                for file in storage.resolve(folder).glob("*"):
                    relative = f"{folder}/{file.name}"
                    if not STORAGE_FILE.fullmatch(relative) or file.is_symlink():
                        continue
                    if relative not in tracked and file.is_file() and file.stat().st_mtime < cutoff.replace(
                            tzinfo=timezone.utc).timestamp():
                        candidates.append(relative)
            db.commit()
            for path in candidates:
                storage.delete(path)
            return {"staged_rows": len(staged), "files": len(candidates)}
    finally:
        engine.dispose()
