"""A17 离线对象存储适配器：桶/对象键、HMAC 预签名、上传校验、元数据清理与配额。

只用于离线教学演练：本地 `out/` 落盘，不连真实对象存储/云服务、不联网；
`fixtures/` 与 `data/` 都是构造示例/测试夹具，不是数据集、不进入案例圣经。
演示密钥只从环境变量 `A17_SIGNING_KEY` 读取；真实密钥不写死，未设置环境变量时使用代码内明示占位串（`.env.example` 的占位值与此一致）。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import struct
import time
from pathlib import Path
from typing import Any

ALLOWED_TYPES = ("image/png", "image/jpeg", "image/webp")
DEFAULT_POLICY: dict[str, Any] = {
    "allowed_types": list(ALLOWED_TYPES),
    "max_bytes": 1048576,
    "max_objects_per_seller": 10,
    "retention_days": 30,
    "require_magic_match": True,
    "forbid_metadata": True,
    "require_clean_scan": True,
}

# 固定顺序的违规码；`practice.upload_violations` 与之同源。
VIOLATION_ORDER = (
    "content_type_not_allowed",
    "size_exceeded",
    "magic_mismatch",
    "bad_filename",
    "metadata_residual",
    "scan_pending",
    "scan_infected",
    "quota_exceeded",
    "retention_expired",
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_META_CHUNKS = {b"tEXt", b"zTXt", b"iTXt"}
JPEG_META_MARKERS = {0xE1, 0xE2, 0xFE}
WEBP_META_CHUNKS = {b"EXIF", b"XMP ", b"ICCP"}


def detect_magic(data: bytes) -> str:
    """按文件头识别真实图片类型；不认识返回 unknown。"""
    if data.startswith(PNG_SIGNATURE):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "unknown"


def clean_filename(raw: str | None) -> str:
    """去掉路径片段与控制字符，只留文件名本身（与 A9 同口径）。"""
    value = (raw or "").replace("\\", "/").split("/")[-1].strip()
    return "".join(ch for ch in value if ch.isprintable() and ch not in "\r\n")


def filename_is_safe(raw: str | None) -> bool:
    if not raw:
        return False
    return "/" not in raw and "\\" not in raw and raw == clean_filename(raw)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scrub_png(data: bytes) -> bytes:
    """去掉 PNG 的 tEXt/zTXt/iTXt 元数据块，其余块原样保留。"""
    if not data.startswith(PNG_SIGNATURE):
        return data
    out = bytearray(PNG_SIGNATURE)
    pos = len(PNG_SIGNATURE)
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        chunk_type = data[pos + 4 : pos + 8]
        end = pos + 12 + length
        if end > len(data):
            break
        if chunk_type not in PNG_META_CHUNKS:
            out.extend(data[pos:end])
        pos = end
    return bytes(out)


def scrub_jpeg(data: bytes) -> bytes:
    """去掉 JPEG 的 APP1/APP2/COM 段，其余段与扫描数据原样保留。"""
    if not data.startswith(b"\xff\xd8"):
        return data
    out = bytearray(b"\xff\xd8")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            out.extend(data[pos:])
            return bytes(out)
        marker = data[pos + 1]
        if marker == 0xDA:  # SOS：后面是熵编码数据，原样附上
            out.extend(data[pos:])
            return bytes(out)
        length = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        end = pos + 2 + length
        if end > len(data):
            break
        if marker not in JPEG_META_MARKERS:
            out.extend(data[pos:end])
        pos = end
    return bytes(out)


def scrub_webp(data: bytes) -> bytes:
    """去掉 WebP(RIFF) 里的 EXIF/XMP/ICCP 块，并重算 RIFF 长度；其余块原样保留。"""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return data
    out = bytearray(b"RIFF" + b"\x00\x00\x00\x00" + b"WEBP")
    pos = 12
    while pos + 8 <= len(data):
        fourcc = data[pos : pos + 4]
        size = struct.unpack("<I", data[pos + 4 : pos + 8])[0]
        end = pos + 8 + size + (size & 1)
        if end > len(data):
            end = len(data)
        if fourcc not in WEBP_META_CHUNKS:
            out.extend(data[pos:end])
        pos = end
    out[4:8] = struct.pack("<I", len(out) - 8)
    return bytes(out)


def scrub_metadata(data: bytes, content_type: str) -> bytes:
    if content_type == "image/png":
        return scrub_png(data)
    if content_type == "image/jpeg":
        return scrub_jpeg(data)
    if content_type == "image/webp":
        return scrub_webp(data)
    return data


def has_residual_metadata(data: bytes, content_type: str) -> bool:
    """脱敏后的图片是否仍带可识别元数据块。"""
    if content_type == "image/png":
        return scrub_png(data) != data
    if content_type == "image/jpeg":
        return scrub_jpeg(data) != data
    if content_type == "image/webp":
        return scrub_webp(data) != data
    return False


def upload_violations(meta: dict[str, Any], policy: dict[str, Any]) -> list[str]:
    """按显式 policy 返回违规码列表（固定顺序，空列表表示通过）。

    meta 字段：content_type、size_bytes、magic_type、filename、has_metadata、
    scan_status（clean/pending/infected）、seller_object_count、age_days。
    缺省行为与 practice.upload_violations 的 docstring 一致：allowed_types 缺省为
    ALLOWED_TYPES，max_bytes 缺省 0，require_magic_match/forbid_metadata/require_clean_scan
    缺省 True，max_objects_per_seller 与 retention_days 缺省 0（不限制），scan_status 缺省 pending。
    """
    violations: list[str] = []
    allowed = policy.get("allowed_types", list(ALLOWED_TYPES))
    if meta.get("content_type") not in allowed:
        violations.append("content_type_not_allowed")
    max_bytes = policy.get("max_bytes", 0)
    if not isinstance(meta.get("size_bytes"), int) or meta["size_bytes"] > max_bytes or meta["size_bytes"] <= 0:
        violations.append("size_exceeded")
    if policy.get("require_magic_match", True) and meta.get("magic_type") != meta.get("content_type"):
        violations.append("magic_mismatch")
    if not filename_is_safe(meta.get("filename")):
        violations.append("bad_filename")
    if policy.get("forbid_metadata", True) and meta.get("has_metadata"):
        violations.append("metadata_residual")
    scan_status = meta.get("scan_status", "pending")
    if policy.get("require_clean_scan", True):
        if scan_status == "pending":
            violations.append("scan_pending")
        elif scan_status == "infected":
            violations.append("scan_infected")
        elif scan_status != "clean":
            violations.append("scan_pending")
    max_objects = policy.get("max_objects_per_seller", 0)
    count = meta.get("seller_object_count", 0)
    if max_objects and isinstance(count, int) and count >= max_objects:
        violations.append("quota_exceeded")
    retention_days = policy.get("retention_days", 0)
    age_days = meta.get("age_days", 0)
    if retention_days and isinstance(age_days, int) and age_days > retention_days:
        violations.append("retention_expired")
    return violations


def _canonical_payload(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _get_secret(secret: str | None) -> str:
    if secret:
        return secret
    env_secret = os.environ.get("A17_SIGNING_KEY")
    return env_secret or "local-demo-placeholder"


def presign(
    bucket: str,
    key: str,
    content_type: str,
    max_bytes: int,
    seller_id: str,
    expires_at: float,
    secret: str | None = None,
) -> dict[str, Any]:
    """生成离线 HMAC-SHA256 预签名令牌（限定桶/键/类型/大小/卖家/过期时间）。"""
    payload = {
        "bucket": bucket,
        "key": key,
        "content_type": content_type,
        "max_bytes": max_bytes,
        "seller_id": seller_id,
        "expires_at": expires_at,
    }
    signature = hmac.new(
        _get_secret(secret).encode("utf-8"), _canonical_payload(payload).encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return {**payload, "signature": signature}


def verify_presigned(
    token: dict[str, Any],
    upload: dict[str, Any],
    now: float,
    secret: str | None = None,
) -> list[str]:
    """校验预签名令牌；返回固定顺序的失败码列表：bad_signature、expired、scope_mismatch。"""
    failures: list[str] = []
    payload = {k: token.get(k) for k in ("bucket", "key", "content_type", "max_bytes", "seller_id", "expires_at")}
    expected = hmac.new(
        _get_secret(secret).encode("utf-8"), _canonical_payload(payload).encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, str(token.get("signature", ""))):
        failures.append("bad_signature")
    expires_at = token.get("expires_at", 0)
    if not isinstance(expires_at, (int, float)) or now > expires_at:
        failures.append("expired")
    for field in ("bucket", "key", "content_type", "max_bytes", "seller_id"):
        if upload.get(field) != token.get(field):
            failures.append("scope_mismatch")
            break
    return failures


class LocalBucket:
    """本地目录版对象存储：落盘到 root/bucket/key，附元数据 json。"""

    def __init__(self, root: Path, bucket: str = "a17-teaching") -> None:
        self.root = Path(root)
        self.bucket = bucket

    def _obj_path(self, key: str) -> Path:
        return self.root / self.bucket / "objects" / key

    def put(self, key: str, data: bytes, metadata: dict[str, Any]) -> Path:
        target = self._obj_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        meta_path = target.with_suffix(target.suffix + ".meta.json")
        meta_path.write_text(
            json.dumps({"key": key, "metadata": metadata}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return target

    def get(self, key: str) -> bytes:
        return self._obj_path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self._obj_path(key).exists()

    def list_keys(self) -> list[str]:
        base = self.root / self.bucket / "objects"
        if not base.exists():
            return []
        return sorted(
            p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file() and not p.name.endswith(".meta.json")
        )


def accept_upload(
    data: bytes,
    upload: dict[str, Any],
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """离线服务端最后防线：先清理元数据，再校验；不写盘，调用方决定是否 put。

    `has_metadata` 表示“清理后仍有残留元数据”（例如不支持的格式清理不掉），
    所以正常带注释的合成 PNG 会先被剥离注释再通过，而不是一上来就被拒。
    """
    effective_policy = {**DEFAULT_POLICY, **(policy or {})}
    content_type = str(upload.get("content_type"))
    scrubbed = scrub_metadata(data, content_type)
    detected = detect_magic(data)
    meta = {
        "content_type": upload.get("content_type"),
        "size_bytes": len(data),
        "magic_type": detected,
        "filename": upload.get("filename"),
        "has_metadata": has_residual_metadata(scrubbed, content_type),
        "scan_status": upload.get("scan_status", "pending"),
        "seller_object_count": upload.get("seller_object_count", 0),
        "age_days": upload.get("age_days", 0),
    }
    violations = upload_violations(meta, effective_policy)
    return {
        "status": "fail" if violations else "ok",
        "violations": violations,
        "size_bytes": len(data),
        "checksum_sha256": sha256_hex(data),
        "detected_type": detected,
        "scrubbed_bytes": len(scrubbed),
        "scrubbed_sha256": sha256_hex(scrubbed),
        "metadata_removed": scrubbed != data,
    }


def default_expiry(now: float | None = None, ttl_seconds: int = 300) -> float:
    return (time.time() if now is None else now) + ttl_seconds
