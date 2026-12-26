"""镜像构建清单静态校验（无 Docker）。

读 Dockerfile 文本与 .dockerignore 文本，按契约做静态检查：
基础镜像是否固定标签、WORKDIR、COPY 范围、非 root USER、EXPOSE、HEALTHCHECK、
镜像标签/版本、.dockerignore 是否存在。
这只是静态清单检查，不是 docker build 结果；不调用 Docker，不拉镜像。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from common import (
    check,
    load_text,
    report,
    require_keys,
    require_section,
    skipped,
)

FROM_RE = re.compile(r"^\s*FROM\s+(\S+)", re.IGNORECASE)
WORKDIR_RE = re.compile(r"^\s*WORKDIR\s+\S+", re.IGNORECASE)
COPY_RE = re.compile(r"^\s*(COPY|ADD)\s+(.+)$", re.IGNORECASE)
USER_RE = re.compile(r"^\s*USER\s+(\S+)", re.IGNORECASE)
EXPOSE_RE = re.compile(r"^\s*EXPOSE\s+(\d+)", re.IGNORECASE)
HEALTHCHECK_RE = re.compile(r"^\s*HEALTHCHECK\b", re.IGNORECASE)


def _image_rules(contract: dict[str, Any]) -> dict[str, Any]:
    sec = require_section(contract, "image")
    require_keys(
        sec,
        [
            "forbidden_base_tags",
            "required_dockerignore_patterns",
            "forbidden_copy_sources",
            "min_recommended_tags",
        ],
        "image",
    )
    return sec


def parse_dockerfile(text: str) -> dict[str, Any]:
    lines = [line.rstrip("\n") for line in text.splitlines()]
    logical: list[str] = []
    buffer = ""
    for line in lines:
        if line.strip().startswith("#") or not line.strip():
            continue
        if line.rstrip().endswith("\\"):
            buffer += line.rstrip()[:-1].strip() + " "
            continue
        logical.append(buffer + line.strip())
        buffer = ""
    if buffer:
        logical.append(buffer.strip())

    froms = []
    workdir = False
    copies: list[str] = []
    users: list[str] = []
    expose: list[int] = []
    has_healthcheck = False
    for line in logical:
        m = FROM_RE.match(line)
        if m:
            froms.append(m.group(1))
            continue
        if WORKDIR_RE.match(line):
            workdir = True
            continue
        m = COPY_RE.match(line)
        if m:
            copies.append(line.strip())
            continue
        m = USER_RE.match(line)
        if m:
            users.append(m.group(1))
            continue
        m = EXPOSE_RE.match(line)
        if m:
            expose.append(int(m.group(1)))
            continue
        if HEALTHCHECK_RE.match(line):
            has_healthcheck = True
    return {
        "froms": froms,
        "workdir": workdir,
        "copies": copies,
        "users": users,
        "expose": expose,
        "healthcheck": has_healthcheck,
    }


def _is_pinned(tag: str, forbidden: list[str]) -> bool:
    ref = tag.split("@", 1)[0]
    if tag in forbidden:
        return False
    if "@sha256:" in tag:
        return True
    if ":" not in ref.rsplit("/", 1)[-1]:
        return False
    tag_part = ref.rsplit(":", 1)[-1]
    if not tag_part or tag_part in {"latest"}:
        return False
    return True


def run_image(
    dockerfile_path: str | Path,
    dockerignore_path: str | Path | None,
    image_tag: str | None,
    contract: dict[str, Any],
) -> dict[str, Any]:
    rules = _image_rules(contract)
    text = load_text(dockerfile_path, "Dockerfile")
    parsed = parse_dockerfile(text)
    checks: list[dict[str, Any]] = []

    if not parsed["froms"]:
        checks.append(check("fail", "from", detail="Dockerfile 没有 FROM 指令"))
    else:
        forbidden = [str(t) for t in rules["forbidden_base_tags"]]
        bad = [tag for tag in parsed["froms"] if not _is_pinned(tag, forbidden)]
        if bad:
            checks.append(check("fail", "from_pinned", detail=f"基础镜像标签未固定或使用禁用标签：{bad}"))
        else:
            checks.append(check("pass", "from_pinned", detail=f"基础镜像已固定标签：{parsed['froms']}"))

    if parsed["workdir"]:
        checks.append(check("pass", "workdir", detail="设置了 WORKDIR"))
    else:
        checks.append(check("fail", "workdir", detail="缺少 WORKDIR，相对路径与复制目标不稳定"))

    forbidden_sources = [str(s) for s in rules["forbidden_copy_sources"]]
    copy_problems: list[str] = []
    for line in parsed["copies"]:
        parts = line.split()
        if len(parts) < 3:
            continue
        sources = parts[1:-1]
        for source in sources:
            normalized = source.removeprefix("./").rstrip("/")
            for forbidden in forbidden_sources:
                if normalized == forbidden or normalized.startswith(forbidden + "/"):
                    copy_problems.append(f"{line} 复制了禁止范围 {source}")
                    break
            if source in {".", "./"}:
                copy_problems.append(f"{line} 整目录复制，必须依赖 .dockerignore 排除敏感与本地目录")
    if copy_problems:
        checks.append(check("fail", "copy_scope", detail="；".join(copy_problems)))
    else:
        checks.append(check("pass", "copy_scope", detail=f"{len(parsed['copies'])} 条 COPY 未命中禁止范围"))

    if not parsed["users"]:
        checks.append(check("fail", "non_root_user", detail="缺少 USER，默认以 root 运行"))
    else:
        last_user = parsed["users"][-1]
        if last_user in {"root", "0"}:
            checks.append(check("fail", "non_root_user", detail=f"最后一条 USER 是 {last_user!r}，仍是 root"))
        else:
            checks.append(check("pass", "non_root_user", detail=f"user={last_user}"))

    if parsed["expose"]:
        checks.append(check("pass", "expose", detail=f"EXPOSE={parsed['expose']}"))
    else:
        checks.append(check("fail", "expose", detail="缺少 EXPOSE，端口声明缺失"))

    if parsed["healthcheck"]:
        checks.append(check("pass", "healthcheck", detail="定义了 HEALTHCHECK"))
    else:
        checks.append(check("fail", "healthcheck", detail="缺少 HEALTHCHECK；容器没有健康判断"))

    # .dockerignore
    if dockerignore_path is None:
        checks.append(skipped("dockerignore", "未提供 .dockerignore 路径；缺文件不等于通过"))
    else:
        ignore_text = load_text(dockerignore_path, ".dockerignore")
        entries: set[str] = set()
        for line in ignore_text.splitlines():
            item = line.strip()
            if item and not item.startswith("#"):
                entries.add(item)
        required = [str(p) for p in rules["required_dockerignore_patterns"]]
        missing: list[str] = []
        for pattern in required:
            base = pattern.rstrip("/")
            if pattern not in entries and base not in entries and f"{base}/" not in entries:
                missing.append(pattern)
        if missing:
            checks.append(check("fail", "dockerignore", detail=f".dockerignore 缺少模式：{', '.join(missing)}"))
        else:
            checks.append(check("pass", "dockerignore", detail=f"包含必需忽略模式 {len(required)} 项"))

    # 镜像标签/版本：来自参数或 Dockerfile 尾注
    tag = image_tag
    if tag is None:
        marker = re.search(r"^\s*#\s*image-tag\s*:\s*(\S+)", text, re.MULTILINE | re.IGNORECASE)
        if marker:
            tag = marker.group(1)
    if tag is None:
        checks.append(skipped("image_tag", "未提供 --tag 且 Dockerfile 无 image-tag 注释，跳过标签版本检查"))
    else:
        last_segment = tag.rsplit("/", 1)[-1]
        tag_part = last_segment.rsplit(":", 1)[-1] if ":" in last_segment else ""
        if not tag_part or tag_part == "latest":
            checks.append(check("fail", "image_tag", detail=f"镜像标签 {tag!r} 不可回滚；应使用带版本/哈希的标签"))
        else:
            checks.append(check("pass", "image_tag", detail=f"tag={tag}"))

    # 风险汇总：至少列出命中的风险类别
    risks = []
    if any(item["id"] == "from_pinned" and item["status"] == "fail" for item in checks):
        risks.append("基础镜像标签不固定")
    if any(item["id"] == "non_root_user" and item["status"] == "fail" for item in checks):
        risks.append("以 root 运行")
    if any(item["id"] == "healthcheck" and item["status"] == "fail" for item in checks):
        risks.append("无健康检查")
    if any(item["id"] == "dockerignore" and item["status"] != "pass" for item in checks):
        risks.append(".dockerignore 缺失或不完整")
    if any(item["id"] == "image_tag" and item["status"] == "fail" for item in checks):
        risks.append("镜像标签不可回滚")
    if any(item["id"] == "copy_scope" and item["status"] == "fail" for item in checks):
        risks.append("复制范围过大或含敏感目录")
    out = report("image", dockerfile_path, checks)
    out["risks"] = risks
    out["dockerfile_summary"] = {
        "froms": parsed["froms"],
        "workdir": parsed["workdir"],
        "copy_count": len(parsed["copies"]),
        "users": parsed["users"],
        "expose": parsed["expose"],
        "healthcheck": parsed["healthcheck"],
    }
    return out
