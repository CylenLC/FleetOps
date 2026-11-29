from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import select

from ..config import now
from ..models import Attachment, Expense, Income
from ..security import Current, driver_for
from ..storage import InvalidImage
from .shared import DB, audit, dump, fail, lookup

router = APIRouter(tags=["凭证"])


def metadata(row):
    return dump(row, {"path", "owner_id"})


def linked_attachments(db, parent):
    field = Attachment.expense_id if isinstance(parent, Expense) else Attachment.income_id
    return db.scalars(select(Attachment).where(field == parent.id)
                      .order_by(Attachment.created_at, Attachment.id)).all()


def set_attachments(db, user, parent, ids):
    if len(set(ids)) != len(ids):
        fail(422, "duplicate_attachment", "请选择不同的凭证")
    kind = parent.__tablename__
    current = {row.id: row for row in linked_attachments(db, parent)}
    field = "expense_id" if isinstance(parent, Expense) else "income_id"
    for id in ids:
        if id in current:
            continue
        row = lookup(db, Attachment, id)
        if row.owner_id != user.id or row.expense_id or row.income_id or row.kind != kind:
            fail(404, "attachment_unavailable", "该凭证不可关联")
        setattr(row, field, parent.id)
    for id in current.keys() - set(ids):
        setattr(current[id], field, None)
        current[id].created_at = now()


def can_read(db, user, row):
    if row.expense_id:
        parent = db.get(Expense, row.expense_id)
        return (user.role == "owner" or parent.created_by == user.id
                or (parent.status in {"approved", "revoked"} and parent.driver_id == driver_for(db, user).id))
    if row.income_id:
        return user.role == "owner"
    return row.owner_id == user.id


@router.post("/attachments/{kind}", status_code=201)
def upload(kind: Literal["expenses", "incomes"], request: Request, db: DB, user: Current,
           file: Annotated[UploadFile, File()]):
    if kind == "incomes" and user.role != "owner":
        fail(403, "forbidden", "仅老板可上传运输收入凭证")
    storage = request.app.state.storage
    try:
        id, path, media_type, size_bytes = storage.save_image(kind, file.file)
    except InvalidImage as exc:
        fail(422, "invalid_image", str(exc))
    row = Attachment(id=id, path=path, owner_id=user.id, kind=kind, media_type=media_type, size_bytes=size_bytes)
    try:
        db.add(row)
        db.commit()
    except Exception:
        storage.delete(path)
        raise
    return metadata(row)


@router.get("/attachments/{id}")
def download(id: UUID, request: Request, db: DB, user: Current):
    row = lookup(db, Attachment, str(id))
    if not can_read(db, user, row):
        fail(404, "not_found", "记录不存在")
    try:
        content = request.app.state.storage.read(row.path)
    except FileNotFoundError:
        fail(404, "file_not_found", "凭证文件不存在")
    return Response(content, media_type=row.media_type, headers={
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
        "Content-Disposition": f'inline; filename="{row.path.split("/")[-1]}"',
    })


@router.delete("/attachments/{id}")
def discard(id: UUID, request: Request, db: DB, user: Current):
    row = lookup(db, Attachment, str(id))
    if row.owner_id != user.id:
        fail(404, "not_found", "记录不存在")
    if row.expense_id or row.income_id:
        fail(409, "attachment_linked", "请先在可编辑的费用中移除此凭证")
    path = row.path
    audit(db, user, "discard_attachment", row)
    db.delete(row)
    db.commit()
    request.app.state.storage.delete(path)
    return {"ok": True}
