"""A9 教学文件上传：multipart/form-data 最小解析与校验（不落盘）。

契约（教学 mock，不是 A5 接口、不是平台接口）：
- `POST /api/v1/mock/uploads`，`multipart/form-data`，字段 `file`（必填、单个）、
  `purpose`（可选、仅演示）；
- 允许 `image/png`、`image/jpeg`、`image/webp`，单文件 <= 1 MiB；
- 成功 201：`{"ok": true, "filename", "content_type", "size_bytes", "stored": false}`；
- 失败走 A5 同形错误信封（422 `validation_error`，`details` 为 loc/msg/type 列表）。

只解析、计数与校验，**不写磁盘、不保存文件**；对象存储与生产上传归 A17。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

MAX_UPLOAD_BYTES = 1024 * 1024  # 1 MiB
ALLOWED_TYPES = ("image/png", "image/jpeg", "image/webp")
ALLOWED_FIELDS = ("file", "purpose")
FILENAME_MAX_LENGTH = 120
PURPOSE_MAX_LENGTH = 100
MAX_PARTS = 4


@dataclass
class UploadPart:
    name: str
    filename: str | None
    content_type: str
    size_bytes: int


@dataclass
class ParsedMultipart:
    parts: dict[str, UploadPart] = field(default_factory=dict)
    errors: list[dict[str, str]] = field(default_factory=list)


def _detail(loc: str, msg: str, kind: str = "value_error") -> dict[str, str]:
    return {"loc": loc, "msg": msg, "type": kind}


def clean_filename(raw: str | None) -> str:
    """去掉路径部分与控制字符，只留文件名本身。"""
    value = (raw or "").replace("\\", "/").split("/")[-1].strip()
    return "".join(ch for ch in value if ch.isprintable() and ch not in "\r\n")


def parse_content_type_header(header: str) -> tuple[str, str | None]:
    """拆出 media type 与 boundary 参数；缺 boundary 返回 None。"""
    parts = [part.strip() for part in (header or "").split(";") if part.strip()]
    if not parts:
        return "", None
    media_type = parts[0].lower()
    boundary: str | None = None
    for part in parts[1:]:
        key, _, value = part.partition("=")
        if key.strip().lower() == "boundary":
            boundary = value.strip().strip('"') or None
    return media_type, boundary


def parse_multipart(body: bytes, content_type: str) -> ParsedMultipart:
    """按 boundary 切分 part，只记录 name/filename/content_type/size，不保留文件内容。"""
    result = ParsedMultipart()
    media_type, boundary = parse_content_type_header(content_type)
    if media_type != "multipart/form-data" or not boundary:
        result.errors.append(
            _detail("file", "请求必须是 multipart/form-data 且带 boundary", "value_error")
        )
        return result
    marker = ("--" + boundary).encode("latin-1")
    chunks = body.split(marker)
    if len(chunks) < 2:
        result.errors.append(_detail("file", "multipart 请求体格式无效", "value_error"))
        return result
    for chunk in chunks:
        if not chunk or chunk in (b"--\r\n", b"--", b"\r\n"):
            continue
        if chunk.startswith(b"\r\n"):
            chunk = chunk[2:]
        if chunk.endswith(b"\r\n"):
            chunk = chunk[:-2]
        head, sep, payload = chunk.partition(b"\r\n\r\n")
        if not sep:
            continue
        header_lines = head.decode("latin-1", errors="replace").split("\r\n")
        disposition = ""
        part_type = "application/octet-stream"
        for line in header_lines:
            key, _, value = line.partition(":")
            if key.strip().lower() == "content-disposition":
                disposition = value.strip()
            elif key.strip().lower() == "content-type":
                part_type = value.strip().lower()
        name, filename = "", None
        for item in disposition.split(";"):
            key, _, value = item.strip().partition("=")
            cleaned = value.strip().strip('"')
            if key == "name":
                name = cleaned
            elif key == "filename":
                filename = cleaned
        if name:
            result.parts[name] = UploadPart(
                name=name,
                filename=filename,
                content_type=part_type,
                size_bytes=len(payload),
            )
        if len(result.parts) > MAX_PARTS:
            result.errors.append(_detail("file", "multipart 字段数量超过上限", "value_error"))
            break
    return result


def validate_upload(parsed: ParsedMultipart) -> list[dict[str, str]]:
    """校验字段、类型、大小与文件名；返回 A5 同形 ValidationDetail 列表。"""
    errors: list[dict[str, str]] = list(parsed.errors)
    for name in parsed.parts:
        if name not in ALLOWED_FIELDS:
            errors.append(_detail(name, "不认识的字段；只接受 file 与 purpose", "extra_forbidden"))
    file_part = parsed.parts.get("file")
    if file_part is None:
        errors.append(_detail("file", "缺少必填字段 file", "missing"))
    else:
        if not file_part.filename or not clean_filename(file_part.filename):
            errors.append(_detail("file", "缺少文件名", "value_error"))
        if file_part.content_type not in ALLOWED_TYPES:
            errors.append(
                _detail(
                    "file",
                    "只接受 image/png、image/jpeg、image/webp",
                    "value_error",
                )
            )
        if file_part.size_bytes <= 0:
            errors.append(_detail("file", "文件不能为空", "value_error"))
        if file_part.size_bytes > MAX_UPLOAD_BYTES:
            errors.append(
                _detail(
                    "file",
                    f"文件超过上限 {MAX_UPLOAD_BYTES} 字节（1 MiB）",
                    "value_error",
                )
            )
    purpose_part = parsed.parts.get("purpose")
    if purpose_part is not None:
        if purpose_part.filename:
            errors.append(_detail("purpose", "purpose 不能作为文件字段", "value_error"))
        if purpose_part.size_bytes > PURPOSE_MAX_LENGTH:
            errors.append(
                _detail("purpose", f"purpose 最长 {PURPOSE_MAX_LENGTH} 字节", "value_error")
            )
    return errors


@dataclass(frozen=True)
class UploadOutcome:
    status_code: int
    payload: dict[str, Any]


def handle_upload(body: bytes, content_type: str, request_id: str) -> UploadOutcome:
    """处理一次上传：只校验并返回计数，不保存内容、不写磁盘；错误信封带同一 request_id。"""
    parsed = parse_multipart(body, content_type)
    errors = validate_upload(parsed)
    if errors:
        return UploadOutcome(
            status_code=422,
            payload={
                "error": {
                    "code": "validation_error",
                    "message": "请求参数校验失败",
                    "request_id": request_id,
                    "details": errors,
                }
            },
        )
    file_part = parsed.parts["file"]
    filename = clean_filename(file_part.filename)
    return UploadOutcome(
        status_code=201,
        payload={
            "ok": True,
            "filename": filename,
            "content_type": file_part.content_type,
            "size_bytes": file_part.size_bytes,
            "stored": False,
        },
    )
