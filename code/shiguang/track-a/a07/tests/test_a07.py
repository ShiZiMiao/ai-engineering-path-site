"""A7 离线测试：离线类型样例检查的正例/反例与 A5 契约夹具口径。

不依赖 Node/tsc：测试检查 check_types.py 的文本/JSON 级行为，不是 TypeScript 编译器。
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from check_types import BASE_DIR, run_checks

TS_FILES = ("types.ts", "api-types.ts", "form-types.ts", "props-types.ts")


def copy_project(tmp_path: Path) -> Path:
    target = tmp_path / "a07"
    target.mkdir()
    for name in (*TS_FILES, "tsconfig.json", "main.py", "check_types.py"):
        shutil.copy2(BASE_DIR / name, target / name)
    (target / "fixtures").mkdir()
    shutil.copy2(
        BASE_DIR / "fixtures" / "a5-contract.json", target / "fixtures" / "a5-contract.json"
    )
    return target


def failed_names(base_dir: Path) -> list[str]:
    return [name for name, ok, _ in run_checks(base_dir) if not ok]


def test_checks_all_pass_on_project() -> None:
    assert failed_names(BASE_DIR) == []


def test_fixture_fields_match_a5_schemas() -> None:
    fixture = json.loads((BASE_DIR / "fixtures" / "a5-contract.json").read_text(encoding="utf-8"))
    models = fixture["models"]
    assert models["ItemOut"]["price_yuan"] == "nullable"
    assert models["EscalationRequest"]["callback_url"] == "optional_nullable"
    assert models["JobOut"]["error_code"] == "nullable"
    assert models["JobOut"]["result"] == "nullable"
    assert models["SseChunk"]["wait_ms"] == "optional"
    assert models["SseChunk"]["error_code"] == "optional"
    assert models["ErrorDetail"]["details"] == "optional"
    assert models["ApiError"]["details"] == "optional"
    assert models["ApiError"]["retry_after"] == "optional"
    assert set(models["ErrorDetail"]) == {"code", "message", "request_id", "details"}
    assert set(models["ApiError"]) == {
        "code",
        "message",
        "request_id",
        "details",
        "retry_after",
    }
    assert models["SseChunk"]["request_id"] == "nullable"
    assert set(models["ItemOut"]) == {
        "item_id",
        "title",
        "price",
        "condition",
        "category",
        "price_yuan",
    }


def test_a5_schemas_agree_with_fixture_models() -> None:
    """只读解析 A5 schemas.py 的类字段集合，与夹具对照（不修改 A5）。"""
    import ast

    a5_schemas = BASE_DIR.parent / "a05" / "schemas.py"
    if not a5_schemas.is_file():
        pytest.skip("未找到 A5 schemas.py，跳过跨章对照")
    tree = ast.parse(a5_schemas.read_text(encoding="utf-8"))
    a5_fields: dict[str, list[str]] = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            fields = []
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                    fields.append(stmt.target.id)
            if fields:
                a5_fields[node.name] = fields
    fixture = json.loads((BASE_DIR / "fixtures" / "a5-contract.json").read_text(encoding="utf-8"))
    for model in (
        "ItemOut",
        "ConsultationRequest",
        "ConsultationResponse",
        "TokenRequest",
        "SessionRequest",
        "TokenResponse",
        "SessionResponse",
        "LogoutResponse",
        "Principal",
        "EscalationRequest",
        "JobAccepted",
        "JobOut",
        "ValidationDetail",
        "ErrorDetail",
        "ErrorResponse",
    ):
        assert model in a5_fields, f"A5 schemas.py 缺模型 {model}"
        assert set(fixture["models"][model]) == set(a5_fields[model]), model


def test_missing_field_in_interface_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "api-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("  condition: string;\n", "", 1), encoding="utf-8")
    assert "ItemOut 字段集合与夹具一致" in failed_names(project)


def test_wrong_nullability_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "api-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("price_yuan: number | null;", "price_yuan: number;", 1), encoding="utf-8"
    )
    failed = failed_names(project)
    assert "ItemOut 可选/可空标记与夹具一致" in failed


def test_optional_made_required_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "api-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("wait_ms?: number;", "wait_ms: number;", 1), encoding="utf-8")
    failed = failed_names(project)
    assert "SseChunk 可选/可空标记与夹具一致" in failed


def test_misspelled_field_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "api-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("price_yuan: number | null;", "priceYuan: number | null;", 1), encoding="utf-8"
    )
    failed = failed_names(project)
    assert "ItemOut 字段集合与夹具一致" in failed


def test_bare_any_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(text + "\nexport const bad: any = 1;\n", encoding="utf-8")
    assert "types.ts 无裸 any" in failed_names(project)


def test_react_import_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "props-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text('import React from "react";\n' + text, encoding="utf-8")
    assert "props-types.ts 不导入 React" in failed_names(project)


def test_missing_file_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    (project / "form-types.ts").unlink()
    assert "类型文件存在：form-types.ts" in failed_names(project)


def test_tsconfig_strict_required(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "tsconfig.json"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace('"strict": true', '"strict": false'), encoding="utf-8")
    assert "tsconfig.json 启用 strict" in failed_names(project)


def test_form_fields_match_a6_forms() -> None:
    html = (BASE_DIR.parent / "a06" / "static" / "index.html").read_text(encoding="utf-8")
    for field in ("username", "password", "item_id", "question", "reason"):
        assert f'name="{field}"' in html
    fixture = json.loads((BASE_DIR / "fixtures" / "a5-contract.json").read_text(encoding="utf-8"))
    assert set(fixture["models"]["LoginForm"]) == {"username", "password"}
    assert set(fixture["models"]["ConsultForm"]) == {"item_id", "question"}
    assert set(fixture["models"]["EscalationForm"]) == {"item_id", "reason"}
