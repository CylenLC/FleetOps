import os
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 24_000_000
FORMATS = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}


class InvalidImage(ValueError):
    pass


class LocalStorageService:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def resolve(self, relative: str) -> Path:
        fragment = Path(relative)
        if fragment.is_absolute() or ".." in fragment.parts:
            raise ValueError("Invalid attachment path")
        candidate = (self.root / fragment).resolve()
        if not candidate.is_relative_to(self.root) or candidate == self.root:
            raise ValueError("Invalid attachment path")
        return candidate

    def save_image(self, kind, stream):
        if kind not in {"expenses", "incomes"}:
            raise ValueError("Invalid attachment kind")
        source = stream.read(MAX_IMAGE_BYTES + 1)
        if not 0 < len(source) <= MAX_IMAGE_BYTES:
            raise InvalidImage("凭证图片大小须在 8 MB 以内")
        try:
            with Image.open(BytesIO(source), formats=list(FORMATS)) as image:
                if image.width * image.height > MAX_PIXELS or getattr(image, "n_frames", 1) != 1:
                    raise InvalidImage("凭证须为静态图片，且不超过 2400 万像素")
                format = image.format
                image.load()
                cleaned = ImageOps.exif_transpose(image).convert("RGB")
                cleaned.info.clear()
                output = BytesIO()
                cleaned.save(output, format=format)
        except (OSError, UnidentifiedImageError, Image.DecompressionBombError, SyntaxError, ValueError) as exc:
            if isinstance(exc, InvalidImage):
                raise
            raise InvalidImage("请上传有效的 JPEG、PNG 或 WebP 图片") from exc
        extension, media_type = FORMATS[format]
        content = output.getvalue()
        if len(content) > MAX_IMAGE_BYTES:
            raise InvalidImage("处理后的图片超过 8 MB，请缩小后重试")
        id = str(uuid4())
        relative = f"{kind}/{id}.{extension}"
        path = self.resolve(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        try:
            with temporary.open("xb") as file:
                file.write(content)
                file.flush()
                os.fsync(file.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
        return id, relative, media_type, len(content)

    def read(self, relative):
        return self.resolve(relative).read_bytes()

    def delete(self, relative):
        self.resolve(relative).unlink(missing_ok=True)
