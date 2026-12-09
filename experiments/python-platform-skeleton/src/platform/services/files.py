"""File service: content-addressed storage, scanning, signed access.

REQ-PLT-109.  Bytes are stored under ``<root>/<aa>/<bb>/<sha256>`` so identical
uploads are de-duplicated and a tampered file is detectable.  The scanner is a
pluggable callable (ClamAV in production, a no-op in tests) and files stay in
``PENDING`` until scanned.
"""

from __future__ import annotations

import hashlib
import hmac
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from cmms.config import get_settings
from cmms.platform import audit
from cmms.platform.kernel import context as ctx
from cmms.platform.kernel.errors import ForbiddenError, NotFoundError, ValidationError
from cmms.platform.kernel.time import utcnow
from cmms.platform.services.models import Attachment, ScanStatus

__all__ = ["FileStore", "download_attachment", "scan_attachment", "signed_url", "upload_attachment"]

ALLOWED_MIME_PREFIXES = (
    "image/",
    "application/pdf",
    "application/json",
    "application/zip",
    "application/vnd.openxmlformats-officedocument",
    "application/vnd.ms-excel",
    "text/",
    "audio/",
    "video/",
)

Scanner = Callable[[bytes, str], tuple[ScanStatus, str | None]]


class FileStore:
    """Content-addressed blob store on a local filesystem."""

    def __init__(self, root: Path | str | None = None) -> None:
        self.root = Path(root) if root is not None else get_settings().file_storage_root
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, digest: str) -> Path:
        return self.root / digest[:2] / digest[2:4] / digest

    def put(self, data: bytes) -> tuple[str, int]:
        digest = hashlib.sha256(data).hexdigest()
        path = self._path(digest)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(path)
        return digest, len(data)

    def get(self, digest: str) -> bytes:
        path = self._path(digest)
        if not path.exists():
            raise NotFoundError("file", digest)
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ForbiddenError("Stored file failed its integrity check.")
        return data

    def exists(self, digest: str) -> bool:
        return self._path(digest).exists()

    def delete(self, digest: str) -> None:
        path = self._path(digest)
        if path.exists():
            path.unlink()


def _validate_upload(file_name: str, mime_type: str, size: int) -> None:
    settings = get_settings()
    if size <= 0:
        raise ValidationError("The uploaded file is empty.")
    if size > settings.max_upload_mb * 1024 * 1024:
        raise ValidationError(f"The file exceeds the {settings.max_upload_mb} MB upload limit.")
    if not any(mime_type.startswith(prefix) for prefix in ALLOWED_MIME_PREFIXES):
        raise ValidationError(f"File type '{mime_type}' is not allowed.")
    if "/" in file_name or "\\" in file_name or file_name.startswith("."):
        raise ValidationError("Invalid file name.")


def upload_attachment(
    session: Session,
    *,
    entity_type: str,
    entity_id: uuid.UUID,
    file_name: str,
    mime_type: str,
    data: bytes,
    classification: str = "internal",
    description: str | None = None,
    store: FileStore | None = None,
) -> Attachment:
    """Store bytes and create the attachment metadata row."""
    _validate_upload(file_name, mime_type, len(data))
    blob = store or FileStore()
    digest, size = blob.put(data)
    principal = ctx.current_context().principal
    attachment = Attachment(
        entity_type=entity_type,
        entity_id=entity_id,
        file_name=file_name,
        mime_type=mime_type,
        size_bytes=size,
        sha256=digest,
        storage_key=f"{digest[:2]}/{digest[2:4]}/{digest}",
        scan_status=ScanStatus.PENDING,
        classification=classification,
        description=description,
        created_by=principal.id if principal else None,
    )
    session.add(attachment)
    session.flush()
    audit.record(
        session,
        action="platform.attachment.uploaded",
        entity_type=entity_type,
        entity_id=entity_id,
        after={"attachment_id": str(attachment.id), "file_name": file_name, "sha256": digest, "size_bytes": size},
    )
    return attachment


def scan_attachment(session: Session, attachment_id: uuid.UUID, scanner: Scanner | None = None) -> Attachment:
    """Run the scanner and update the attachment status."""
    attachment = session.get(Attachment, attachment_id)
    if attachment is None or attachment.is_deleted:
        raise NotFoundError("attachment", attachment_id)
    if scanner is None:
        status, detail = ScanStatus.CLEAN, None
    else:
        data = FileStore().get(attachment.sha256)
        status, detail = scanner(data, attachment.file_name)
    attachment.scan_status = status
    attachment.scanned_at = utcnow()
    session.flush()
    audit.record(
        session,
        action="platform.attachment.scanned",
        entity_type=attachment.entity_type,
        entity_id=attachment.entity_id,
        after={"attachment_id": str(attachment.id), "status": status.value, "detail": detail},
    )
    return attachment


def download_attachment(
    session: Session, attachment_id: uuid.UUID, *, store: FileStore | None = None
) -> tuple[bytes, Attachment]:
    attachment = session.get(Attachment, attachment_id)
    if attachment is None or attachment.is_deleted:
        raise NotFoundError("attachment", attachment_id)
    if attachment.scan_status == ScanStatus.INFECTED:
        raise ForbiddenError("This file failed the malware scan and cannot be downloaded.")
    data = (store or FileStore()).get(attachment.sha256)
    return data, attachment


def signed_url(attachment: Attachment, *, expires_in: int = 300) -> str:
    """Return a time-limited, HMAC-signed download path for the attachment."""
    settings = get_settings()
    expires = int(utcnow().timestamp()) + expires_in
    payload = f"{attachment.id}:{expires}"
    signature = hmac.new(settings.jwt_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"/api/v1/platform/files/{attachment.id}?expires={expires}&signature={signature}"


def verify_signature(attachment_id: uuid.UUID, expires: int, signature: str) -> bool:
    settings = get_settings()
    if expires < int(utcnow().timestamp()):
        return False
    payload = f"{attachment_id}:{expires}"
    expected = hmac.new(settings.jwt_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def attachment_dict(attachment: Attachment) -> dict[str, Any]:  # pragma: no cover - serialization helper
    return {
        "id": str(attachment.id),
        "file_name": attachment.file_name,
        "mime_type": attachment.mime_type,
        "size_bytes": attachment.size_bytes,
        "sha256": attachment.sha256,
        "scan_status": attachment.scan_status.value,
        "classification": attachment.classification,
        "created_at": attachment.created_at.isoformat(),
    }
