import hashlib
import hmac
import io
import os
import uuid
from pathlib import Path
from typing import Any

import skops.io as sio


class ModelIntegrityError(RuntimeError):
    """Raised when an ML artifact fails path containment, SHA-256 verification, or type checks."""


ALLOWED_SKOPS_TYPE_PREFIXES: tuple[str, ...] = (
    "sklearn.",
    "numpy.",
    "scipy.",
    "builtins.",
)


def _validate_skops_types(untrusted_types: list[str]) -> None:
    disallowed = [
        t for t in untrusted_types if not t.startswith(ALLOWED_SKOPS_TYPE_PREFIXES)
    ]
    if disallowed:
        raise ModelIntegrityError(
            f"Refusing to load ML artifact containing untrusted types: {disallowed}"
        )


def save_verified_artifact(
    bundle: dict[str, Any],
    *,
    artifacts_dir: str | Path,
    server_id: uuid.UUID,
    version: str,
) -> tuple[str, str]:
    """
    Serialize an Isolation Forest bundle via `skops.io` and write both `.skops` and `.sha256`
    manifest atomically inside `<artifacts_dir>/<server_id>/`.
    Returns `(artifact_relpath, sha256_checksum)`.
    """
    if "/" in version or "\\" in version or ".." in version:
        raise ValueError("Invalid model version identifier")

    root = Path(artifacts_dir).resolve()
    server_dir = (root / str(server_id)).resolve()
    if not server_dir.is_relative_to(root):
        raise ModelIntegrityError("Artifact directory escaped root boundary")

    server_dir.mkdir(parents=True, exist_ok=True)

    buf = io.BytesIO()
    sio.dump(bundle, buf)
    raw_bytes = buf.getvalue()
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()

    final_path = server_dir / f"{version}.skops"
    tmp_path = server_dir / f".{version}.{os.getpid()}.tmp"
    tmp_path.write_bytes(raw_bytes)
    tmp_path.replace(final_path)

    manifest_path = server_dir / f"{version}.skops.sha256"
    manifest_path.write_text(f"{sha256_hex}  {final_path.name}\n", encoding="utf-8")

    relpath = final_path.relative_to(root).as_posix()
    return relpath, sha256_hex


def load_verified_artifact(
    *,
    artifacts_dir: str | Path,
    artifact_relpath: str,
    expected_sha256: str,
) -> dict[str, Any]:
    """
    Fail-closed, TOCTOU-free artifact loader:
    1. Enforces strict containment under `artifacts_dir`
    2. Reads artifact bytes into memory ONCE and verifies SHA-256 via `hmac.compare_digest`
    3. Audits `skops.io.get_untrusted_types()` against `ALLOWED_SKOPS_TYPE_PREFIXES`
    4. Deserializes directly from the verified in-memory `BytesIO` buffer
    """
    root = Path(artifacts_dir).resolve()
    target = (root / artifact_relpath).resolve()
    if not target.is_relative_to(root):
        raise ModelIntegrityError("Artifact path traversal rejected")

    if not target.is_file():
        raise ModelIntegrityError(f"Model artifact missing on disk: {artifact_relpath}")

    raw_bytes = target.read_bytes()
    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if not hmac.compare_digest(actual_sha256, expected_sha256.strip().lower()):
        raise ModelIntegrityError(
            "SHA-256 checksum mismatch — refusing to deserialize tampered ML artifact"
        )

    untrusted = list(sio.get_untrusted_types(file=io.BytesIO(raw_bytes)))
    _validate_skops_types(untrusted)

    loaded = sio.load(io.BytesIO(raw_bytes), trusted=untrusted)
    if not isinstance(loaded, dict) or "pipeline" not in loaded:
        raise ModelIntegrityError("Malformed skops model bundle structure")
    return loaded
