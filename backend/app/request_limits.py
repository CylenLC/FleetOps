from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from .storage import MAX_IMAGE_BYTES


class LimitRequestBody:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH", "DELETE"}:
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        is_upload = scope["path"] in {"/api/v1/attachments/expenses", "/api/v1/attachments/incomes"}
        limit = MAX_IMAGE_BYTES + 256 * 1024 if is_upload else 256 * 1024
        detail = {"code": "body_too_large", "message": "请求内容超过允许大小"}
        length = headers.get("content-length", "")
        if length.isdecimal() and int(length) > limit:
            await JSONResponse({"error": detail}, status_code=413)(scope, receive, send)
            return

        size = 0

        async def limited_receive():
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > limit:
                raise HTTPException(413, detail)
            return message

        await self.app(scope, limited_receive, send)
