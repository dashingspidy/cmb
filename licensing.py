import base64
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import HTTPException, Request
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey
from packaging.specifiers import SpecifierSet
from packaging.version import Version
from pydantic import BaseModel, ConfigDict

LICENSE_ENFORCEMENT = os.getenv("LICENSE_ENFORCEMENT", "disabled").lower()
LICENSE_FILE_PATH = Path(os.getenv("LICENSE_FILE_PATH", "config/license.json"))
LICENSE_PUBLIC_KEY = os.getenv("LICENSE_PUBLIC_KEY", "")
LICENSE_PUBLIC_KEY_PATH = Path(os.getenv("LICENSE_PUBLIC_KEY_PATH", "config/license_public_key.txt"))
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")


class LicenseFeatures(BaseModel):
    documents: bool = False
    knowledge_chat: bool = False
    operations: bool = False
    database_connectors: bool = False
    reports: bool = False
    workflows: bool = False


class LicenseLimits(BaseModel):
    max_users: int | None = None
    max_documents: int | None = None


class LicensePayload(BaseModel):
    schema_version: int
    customer_id: str
    license_id: str
    email: str
    edition: str
    issued_at: datetime
    expires_at: datetime | None = None
    version_range: str
    features: LicenseFeatures
    limits: LicenseLimits = LicenseLimits()

    model_config = ConfigDict(extra="forbid")


class LicenseDocument(BaseModel):
    payload: LicensePayload
    signature: str

    model_config = ConfigDict(extra="forbid")


@dataclass
class LicenseRuntimeState:
    enforcement: Literal["disabled", "required"]
    document: LicenseDocument | None


def canonical_payload(payload: LicensePayload) -> bytes:
    return json.dumps(
        payload.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def decode_public_key() -> VerifyKey:
    public_key = LICENSE_PUBLIC_KEY
    if not public_key and LICENSE_PUBLIC_KEY_PATH.exists():
        public_key = LICENSE_PUBLIC_KEY_PATH.read_text(encoding="utf-8").strip()

    if not public_key:
        raise RuntimeError(
            "LICENSE_PUBLIC_KEY or LICENSE_PUBLIC_KEY_PATH must be set when license enforcement is enabled"
        )

    try:
        return VerifyKey(base64.b64decode(public_key))
    except Exception as exc:  # pragma: no cover - defensive validation
        raise RuntimeError("LICENSE_PUBLIC_KEY is not a valid base64-encoded Ed25519 key") from exc


def read_license_document() -> LicenseDocument:
    if not LICENSE_FILE_PATH.exists():
        raise RuntimeError(f"License file not found: {LICENSE_FILE_PATH}")

    with LICENSE_FILE_PATH.open("r", encoding="utf-8") as handle:
        raw_document = json.load(handle)

    return LicenseDocument.model_validate(raw_document)


def verify_license_document(document: LicenseDocument):
    verify_key = decode_public_key()

    try:
        verify_key.verify(
            canonical_payload(document.payload),
            base64.b64decode(document.signature),
        )
    except (BadSignatureError, ValueError) as exc:
        raise RuntimeError("License signature verification failed") from exc

    now = datetime.now(timezone.utc)
    expires_at = document.payload.expires_at
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < now:
            raise RuntimeError("License has expired")

    if Version(APP_VERSION) not in SpecifierSet(document.payload.version_range):
        raise RuntimeError(
            f"Application version {APP_VERSION} is outside licensed range {document.payload.version_range}"
        )


def load_runtime_license() -> LicenseRuntimeState:
    if LICENSE_ENFORCEMENT not in {"disabled", "required"}:
        raise RuntimeError("LICENSE_ENFORCEMENT must be either 'disabled' or 'required'")

    if LICENSE_ENFORCEMENT == "disabled":
        return LicenseRuntimeState(enforcement="disabled", document=None)

    document = read_license_document()
    verify_license_document(document)
    return LicenseRuntimeState(enforcement="required", document=document)


def get_license_state(request: Request) -> LicenseRuntimeState:
    return request.app.state.license_state


def require_license_feature(feature_name: str):
    def dependency(request: Request):
        state = get_license_state(request)
        if state.document is None:
            return

        features = state.document.payload.features
        if not getattr(features, feature_name, False):
            raise HTTPException(status_code=403, detail="Feature not licensed")

    return dependency
