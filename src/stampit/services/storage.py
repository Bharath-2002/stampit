"""Image compression + Supabase Storage upload.

Everything is stored as WebP to stay inside the 1 GB free tier. Uploads go
through Supabase's Storage REST API with the service-role key (server-only).
"""

import io

import httpx
from PIL import Image, ImageOps

from stampit.services.config import Settings
from stampit.services.errors import AppError, ValidationError


class StorageService:
    def __init__(self, settings: Settings):
        self._s = settings

    # ── image processing ────────────────────────────────────────────────
    @staticmethod
    def to_webp(data: bytes, *, max_dim: int = 1400, quality: int = 82) -> bytes:
        try:
            img = Image.open(io.BytesIO(data))
            img = ImageOps.exif_transpose(img).convert("RGB")
        except Exception as exc:  # noqa: BLE001 - Pillow raises many types
            raise ValidationError("Unsupported or corrupt image") from exc

        w, h = img.size
        if max(w, h) > max_dim:
            scale = max_dim / max(w, h)
            img = img.resize((round(w * scale), round(h * scale)), Image.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="WEBP", quality=quality, method=6)
        return buf.getvalue()

    # ── upload ──────────────────────────────────────────────────────────
    async def upload_webp(self, bucket: str, path: str, webp: bytes) -> str:
        """Upload bytes (already WebP) and return the public URL."""
        if not self._s.supabase_url or not self._s.supabase_service_key:
            raise AppError("Storage is not configured", code="storage_unconfigured")

        endpoint = f"{self._s.supabase_url}/storage/v1/object/{bucket}/{path}"
        headers = {
            "Authorization": f"Bearer {self._s.supabase_service_key}",
            "apikey": self._s.supabase_service_key,
            "Content-Type": "image/webp",
            "x-upsert": "true",
            "cache-control": "public, max-age=31536000, immutable",
        }
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(endpoint, content=webp, headers=headers)
        if resp.status_code >= 300:
            raise AppError(
                f"Storage upload failed ({resp.status_code}): {resp.text}",
                code="storage_error",
            )
        return (
            f"{self._s.supabase_url}/storage/v1/object/public/{bucket}/{path}"
        )

    async def store_image(self, bucket: str, path: str, raw: bytes, **opts) -> str:
        """Compress raw image bytes to WebP and upload; returns public URL."""
        return await self.upload_webp(bucket, path, self.to_webp(raw, **opts))
