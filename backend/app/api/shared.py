import hashlib
import json
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from ..db import session
from ..models import Audit, Operation

DB = Annotated[Session, Depends(session)]
Key = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=80, pattern=r"^[a-zA-Z0-9_.:-]+$")]
Page = Annotated[int, Query(ge=1, le=100_000)]
Limit = Annotated[int, Query(ge=1, le=100)]
Search = Annotated[str, Query(max_length=150)]


def fail(status: int, code: str, message: str):
    raise HTTPException(status, {"code": code, "message": message})


def lookup(db, model, id):
    row = db.get(model, id)
    if row is None:
        fail(404, "not_found", "记录不存在")
    return row


def dump(row, exclude=()):
    # Callers explicitly exclude account secrets and private file paths.
    if row is None:
        return None
    return {field.key: getattr(row, field.key) for field in inspect(row).mapper.column_attrs
            if field.key not in exclude}


def page(db, stmt, number, limit, serialize=dump):
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.scalars(stmt.offset((number - 1) * limit).limit(limit)).all()
    return {"items": [serialize(row) for row in rows], "total": total, "page": number, "limit": limit}


def audit(db, user, action, row, data=None):
    db.add(Audit(operator_id=user.id, action=action, entity=row.__tablename__,
                 entity_id=str(row.id), data=data or {}))


def operation(db, user, scope, key, payload, run):
    fingerprint = hashlib.sha256(json.dumps(
        payload.model_dump(mode="json") if payload is not None else None,
        sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode()).hexdigest()
    prior = db.get(Operation, (user.id, scope, key))
    if prior:
        if prior.fingerprint != fingerprint:
            fail(409, "idempotency_conflict", "同一操作编号不能用于不同数据")
        return {**prior.result, "replayed": True}
    result = run()
    db.add(Operation(user_id=user.id, scope=scope, key=key, fingerprint=fingerprint, result=result))
    db.commit()
    return {**result, "replayed": False}
