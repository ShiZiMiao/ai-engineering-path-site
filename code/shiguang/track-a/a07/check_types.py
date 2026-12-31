"""A7 离线类型样例检查（Python 标准库）。

说明：这是文本/JSON 级离线检查，不是 TypeScript 编译器，不等于 `tsc --noEmit` 通过。
它检查：文件齐全、关键结构存在、接口字段与 `fixtures/a5-contract.json` 一致（含可选/可空标记）、
form/props 字段与 A6 表单一致、无裸 any、无 React 导入、无未授权新增字段。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FIXTURE_PATH = BASE_DIR / "fixtures" / "a5-contract.json"

TS_FILES = ("types.ts", "api-types.ts", "form-types.ts", "props-types.ts")
MODEL_FILES = {
    "ApiResult": "api-types.ts",
    "ValidationDetail": "api-types.ts",
    "ErrorDetail": "api-types.ts",
    "ApiError": "api-types.ts",
    "ErrorResponse": "api-types.ts",
    "ItemOut": "api-types.ts",
    "ConsultationRequest": "api-types.ts",
    "ConsultationResponse": "api-types.ts",
    "TokenRequest": "api-types.ts",
    "SessionRequest": "api-types.ts",
    "TokenResponse": "api-types.ts",
    "SessionResponse": "api-types.ts",
    "LogoutResponse": "api-types.ts",
    "Principal": "api-types.ts",
    "EscalationRequest": "api-types.ts",
    "JobAccepted": "api-types.ts",
    "JobOut": "api-types.ts",
    "SseChunk": "api-types.ts",
    "LoginForm": "form-types.ts",
    "ConsultForm": "form-types.ts",
    "EscalationForm": "form-types.ts",
    "ItemListProps": "props-types.ts",
    "StatusBadgeProps": "props-types.ts",
    "ErrorBannerProps": "props-types.ts",
}

INTERFACE_RE = re.compile(r"export interface (\w+)\s*\{([^}]*)\}", re.DOTALL)
FIELD_RE = re.compile(r"^\s*(\w+)(\?)?\s*:\s*(.+?)$")
BARE_ANY_RE = re.compile(r"(?<![A-Za-z0-9_\"'])any(?![A-Za-z0-9_\"'])")
REACT_IMPORT_RE = re.compile(r"""from\s+["']react""")


def parse_interfaces(text: str) -> dict[str, dict[str, str]]:
    """解析 TS 源中的 export interface（含单行与多行写法）；返回 {接口名: {字段: '?/:类型'}}。"""
    models: dict[str, dict[str, str]] = {}
    without_comments = re.sub(r"//.*", "", text)
    for match in INTERFACE_RE.finditer(without_comments):
        name, body = match.group(1), match.group(2)
        fields: dict[str, str] = {}
        for segment in body.split(";"):
            field_match = FIELD_RE.match(segment.strip())
            if field_match:
                field, optional, type_text = field_match.groups()
                fields[field] = (optional or "") + ":" + type_text.strip()
        models[name] = fields
    return models


def classify_kind(field_decl: str) -> str:
    optional = field_decl.startswith("?")
    type_text = field_decl.split(":", 1)[1] if ":" in field_decl else ""
    has_null = bool(re.search(r"\|\s*null\b", type_text)) or type_text.strip() == "null"
    if optional and has_null:
        return "optional_nullable"
    if optional:
        return "optional"
    if has_null:
        return "nullable"
    return "required"


def run_checks(base_dir: Path = BASE_DIR) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, bool(ok), detail))

    texts: dict[str, str] = {}
    for filename in TS_FILES:
        path = base_dir / filename
        exists = path.is_file()
        check(f"类型文件存在：{filename}", exists)
        if exists:
            texts[filename] = path.read_text(encoding="utf-8")
    fixture_path = base_dir / "fixtures" / "a5-contract.json"
    fixture_exists = fixture_path.is_file()
    check("夹具存在：fixtures/a5-contract.json", fixture_exists)
    tsconfig_path = base_dir / "tsconfig.json"
    check("tsconfig.json 存在", tsconfig_path.is_file())
    if not texts or not fixture_exists:
        return results

    for name, filename in MODEL_FILES.items():
        if name == "ApiResult":
            check(
                "ApiResult<T> 判别联合存在", "export type ApiResult<T>" in texts.get(filename, "")
            )
            continue
        models = parse_interfaces(texts.get(filename, ""))
        check(f"interface {name} 存在", name in models)

    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    fixture_models: dict[str, dict[str, str]] = fixture.get("models", {})
    for model_name, kinds in fixture_models.items():
        filename = MODEL_FILES.get(model_name)
        if filename is None:
            continue
        models = parse_interfaces(texts.get(filename, ""))
        actual = models.get(model_name)
        if actual is None:
            continue
        expected_fields = dict(kinds)
        actual_fields = {field: classify_kind(decl) for field, decl in actual.items()}
        same_fields = set(expected_fields) == set(actual_fields)
        check(f"{model_name} 字段集合与夹具一致", same_fields)
        if same_fields:
            mismatched = sorted(
                field for field in expected_fields if expected_fields[field] != actual_fields[field]
            )
            check(
                f"{model_name} 可选/可空标记与夹具一致",
                not mismatched,
                "不一致：" + ", ".join(mismatched) if mismatched else "",
            )

    # 静态约定：无裸 any、无 React 导入、有 import type/export type
    for filename in TS_FILES:
        text = re.sub(r"//.*", "", texts.get(filename, ""))
        check(f"{filename} 无裸 any", not BARE_ANY_RE.search(text))
        check(f"{filename} 不导入 React", not REACT_IMPORT_RE.search(texts.get(filename, "")))
    check(
        "api-types.ts 用 import type 引用 types.ts",
        "import type {" in texts.get("api-types.ts", ""),
    )
    check(
        "api-types.ts 的 ApiResult<T> 收窄说明含 判 key 写法",
        '"cancelled" in result' in texts.get("api-types.ts", "")
        and '"networkError" in result' in texts.get("api-types.ts", ""),
    )
    check("props-types.ts 不写 React 组件/hooks", "useState" not in texts.get("props-types.ts", ""))
    check(
        "types.ts 有字面量联合 Role/JobStatus/AuthMethod",
        all(
            token in texts.get("types.ts", "")
            for token in ("type Role =", "type JobStatus =", "type AuthMethod =")
        ),
    )
    check(
        "types.ts 有 assertNever 与穷尽检查样例",
        "function assertNever(value: never): never" in texts.get("types.ts", "")
        and "return assertNever(status);" in texts.get("types.ts", ""),
    )
    check(
        "api-types.ts 有类型守卫 isItemOut",
        "function isItemOut(value: unknown): value is ItemOut" in texts.get("api-types.ts", ""),
    )
    check(
        "form-types.ts 有表单运行时校验函数",
        all(
            token in texts.get("form-types.ts", "")
            for token in ("validateLoginForm", "validateConsultForm", "validateEscalationForm")
        ),
    )
    check(
        "form-types.ts 三个校验函数都 trim 输入字段",
        texts.get("form-types.ts", "").count(".trim()") >= 6,
    )
    check(
        "tsconfig.json 启用 strict", '"strict": true' in tsconfig_path.read_text(encoding="utf-8")
    )
    return results


def main_checks_text() -> str:
    return "A7 check_types：离线文本/JSON 级检查，不是 TypeScript 编译器；tsc 是否运行见 RUNS.md。"
