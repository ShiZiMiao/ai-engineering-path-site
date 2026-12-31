"""A9 离线检查测试：check_integration.py 的正反例与只读对照 A5。

不依赖 Node/浏览器：只验证离线文本/结构检查的行为；Vitest/Playwright 本身未运行。
跨章对照只读 A5 的 schemas.py/app.py/errors.py，找不到时跳过并标原因。
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from check_integration import BASE_DIR, extract_route_endpoints, parse_pydantic_models, run_checks

COPY_FILES = (
    "config.py",
    "cors.py",
    "upload.py",
    "mock_server.py",
    "main.py",
    "check_integration.py",
    "ACCESSIBILITY_CHECKLIST.md",
    "CODE_REVIEW_CHECKLIST.md",
    "README.md",
    "RUNS.md",
    "CHECKLIST.md",
    "DATA_CARD.md",
    "review-record.md",
    "requirements.txt",
    "pyproject.toml",
    ".env.example",
    ".gitignore",
)
COPY_DIRS = ("fixtures", "frontend", "tests")


def copy_project(tmp_path: Path) -> Path:
    target = tmp_path / "a09"
    target.mkdir()
    for name in COPY_FILES:
        if (BASE_DIR / name).is_file():
            shutil.copy2(BASE_DIR / name, target / name)
    for dirname in COPY_DIRS:
        if (BASE_DIR / dirname).is_dir():
            shutil.copytree(BASE_DIR / dirname, target / dirname)
    # check_integration 的只读对照找 base_dir.parent / "a05"；在临时目录造一份最小 a05 供对照
    real_a05 = BASE_DIR.parent / "a05"
    fake_a05 = tmp_path / "a05"
    fake_a05.mkdir()
    for source in real_a05.glob("*.py"):
        shutil.copy2(source, fake_a05 / source.name)
    # A8 只读副本比对需要 base_dir.parent / "a08"；只复制比对用到的文件
    real_a08 = BASE_DIR.parent / "a08"
    if real_a08.is_dir() and not (tmp_path / "a08").exists():
        for rel in (
            "src/types/types.ts",
            "src/types/api-types.ts",
            "src/types/form-types.ts",
            "src/types/props-types.ts",
            "src/types/view-state.ts",
            "src/api/endpoints.ts",
            "src/api/guards.ts",
            "src/api/client.ts",
            "src/components/ItemList.tsx",
            "src/components/StatusBadge.tsx",
            "src/components/ErrorBanner.tsx",
        ):
            source = real_a08 / rel
            if source.is_file():
                dest = tmp_path / "a08" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, dest)
    return target


def failed_names(base_dir: Path) -> list[str]:
    return [name for name, ok, _ in run_checks(base_dir) if not ok]


def detail_of(base_dir: Path, name: str) -> str:
    for item_name, ok, detail in run_checks(base_dir):
        if item_name == name and not ok:
            return detail
    return ""


def test_checks_all_pass_on_project() -> None:
    assert failed_names(BASE_DIR) == []


def test_env_file_allowed_when_gitignored(tmp_path: Path) -> None:
    """按 README 复制 .env 跑 mock 后，检查仍应通过（.env 在 .gitignore 里）。"""
    base = copy_project(tmp_path)
    (base / ".env").write_text("A09_MOCK_AUTH_TOKEN=local-demo-mock-token\n", encoding="utf-8")
    assert failed_names(base) == []


def test_rejects_env_not_gitignored(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    gitignore = base / ".gitignore"
    gitignore.write_text(
        "\n".join(
            line
            for line in gitignore.read_text(encoding="utf-8").splitlines()
            if line.strip() != ".env"
        ),
        encoding="utf-8",
    )
    assert "环境变量与 .env 边界" in failed_names(base)


def test_copy_matches_a05_models() -> None:
    a05 = BASE_DIR.parent / "a05"
    schemas = a05 / "schemas.py"
    if not schemas.is_file():
        pytest.skip("未找到 A5 schemas.py，跳过模型对照")
    models = parse_pydantic_models(schemas.read_text(encoding="utf-8"))
    contract = json.loads((BASE_DIR / "fixtures" / "api-contract.json").read_text(encoding="utf-8"))
    for name in (
        "ItemOut",
        "ConsultationRequest",
        "ConsultationResponse",
        "ErrorDetail",
        "ErrorResponse",
    ):
        assert contract["models"][name] == models[name]


def test_extract_route_endpoints() -> None:
    a05 = BASE_DIR.parent / "a05" / "app.py"
    if not a05.is_file():
        pytest.skip("未找到 A5 app.py")
    routes = extract_route_endpoints(a05.read_text(encoding="utf-8"))
    assert ("GET", "/api/v1/items") in routes
    assert ("POST", "/api/v1/consultations") in routes
    assert ("GET", "/api/v1/jobs/{job_id}/events") in routes


def test_rejects_drifted_contract_field(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    contract_path = base / "fixtures" / "api-contract.json"
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    contract["models"]["ItemOut"].append("priceYuan")
    contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
    assert "A5 契约只读对照" in failed_names(base)


def test_rejects_missing_contract_endpoint(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    contract_path = base / "fixtures" / "api-contract.json"
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    contract["endpoints"] = [e for e in contract["endpoints"] if e["path"] != "/api/v1/items"]
    contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
    assert "A5 契约只读对照" in failed_names(base)


def test_rejects_a5_new_route_not_in_contract(tmp_path: Path) -> None:
    """反向漂移：A5 新增路由而契约未登记时，检查应失败。"""
    base = copy_project(tmp_path)
    app = tmp_path / "a05" / "app.py"
    app.write_text(
        app.read_text(encoding="utf-8")
        + '\n    @app.get("/api/v1/extra", summary="新增路由")\n    def extra() -> dict:\n        return {}\n',
        encoding="utf-8",
    )
    assert "A5 契约只读对照" in failed_names(base)
    assert "未登记的路由" in detail_of(base, "A5 契约只读对照")


def test_rejects_a5_new_model_not_in_contract(tmp_path: Path) -> None:
    """反向漂移：A5 新增模型而契约未登记时，检查应失败。"""
    base = copy_project(tmp_path)
    schemas = tmp_path / "a05" / "schemas.py"
    schemas.write_text(
        schemas.read_text(encoding="utf-8") + "\n\nclass ExtraModel(StrictModel):\n    name: str\n",
        encoding="utf-8",
    )
    assert "A5 契约只读对照" in failed_names(base)
    assert "未登记的模型" in detail_of(base, "A5 契约只读对照")


def test_rejects_wildcard_cors_with_credentials(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    cors_path = base / "fixtures" / "cors_config.json"
    cfg = json.loads(cors_path.read_text(encoding="utf-8"))
    cfg["allow_origins"] = ["*"]
    cors_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    assert "CORS 配置与响应头" in failed_names(base)


def test_rejects_cors_missing_expose_headers(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    cors_path = base / "fixtures" / "cors_config.json"
    cfg = json.loads(cors_path.read_text(encoding="utf-8"))
    cfg["expose_headers"] = []
    cors_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    assert "CORS 配置与响应头" in failed_names(base)


def test_rejects_cors_vary_removed_from_actual_headers(tmp_path: Path) -> None:
    """行为检查：删掉 actual_headers 里的 Vary（保留文档字符串里的 Vary）也应失败。"""
    base = copy_project(tmp_path)
    cors = base / "cors.py"
    text = cors.read_text(encoding="utf-8")
    text = text.replace(
        '    headers = {\n        "Access-Control-Allow-Origin": origin,\n        "Vary": "Origin",\n    }',
        '    headers = {\n        "Access-Control-Allow-Origin": origin,\n    }',
    )
    cors.write_text(text, encoding="utf-8")
    assert "CORS 配置与响应头" in failed_names(base)


def test_rejects_localstorage_token(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    auth = base / "frontend" / "src" / "auth.ts"
    auth.write_text(
        auth.read_text(encoding="utf-8") + '\nlocalStorage.setItem("token", "x");\n',
        encoding="utf-8",
    )
    assert "鉴权令牌与存储口径" in failed_names(base)


def test_rejects_upload_removed_size_condition(tmp_path: Path) -> None:
    """行为检查：删掉 1 MiB 判断条件但保留常量，检查也应失败。"""
    base = copy_project(tmp_path)
    upload = base / "upload.py"
    text = upload.read_text(encoding="utf-8")
    text = text.replace("        if file_part.size_bytes > MAX_UPLOAD_BYTES:\n", "")
    upload.write_text(text, encoding="utf-8")
    assert "上传校验与不落盘" in failed_names(base)


def test_rejects_upload_added_text_plain(tmp_path: Path) -> None:
    """行为检查：ALLOWED_TYPES 加 text/plain 后，text/plain 上传会成功，检查应失败。"""
    base = copy_project(tmp_path)
    upload = base / "upload.py"
    text = upload.read_text(encoding="utf-8")
    text = text.replace(
        'ALLOWED_TYPES = ("image/png", "image/jpeg", "image/webp")',
        'ALLOWED_TYPES = ("image/png", "image/jpeg", "image/webp", "text/plain")',
    )
    upload.write_text(text, encoding="utf-8")
    assert "上传校验与不落盘" in failed_names(base)


def test_rejects_upload_writes_disk(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    upload = base / "mock_server.py"
    upload.write_text(
        upload.read_text(encoding="utf-8") + '\ndef save(b):\n    open("x.png", "wb").write(b)\n',
        encoding="utf-8",
    )
    assert "上传校验与不落盘" in failed_names(base)


def test_rejects_a8_copy_drift(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    copy_file = base / "frontend" / "src" / "a8" / "components" / "ErrorBanner.tsx"
    if not (tmp_path / "a08").is_dir():
        pytest.skip("未找到 a08，跳过 A8 副本比对测试")
    copy_file.write_text(
        copy_file.read_text(encoding="utf-8").replace('role="alert"', 'role="status"'),
        encoding="utf-8",
    )
    assert "Vitest/Playwright 源码结构" in failed_names(base)


def test_rejects_wait_for_timeout(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    spec = base / "frontend" / "tests" / "e2e" / "fullstack.spec.ts"
    spec.write_text(
        spec.read_text(encoding="utf-8") + "\n// await page.waitForTimeout(100);\n",
        encoding="utf-8",
    )
    assert "Vitest/Playwright 源码结构" in failed_names(base)


def test_rejects_e2e_consult_step_removed(tmp_path: Path) -> None:
    """删掉 E2E 的提问步骤（标题/注释里的“提问”还在）时，检查也应失败。"""
    base = copy_project(tmp_path)
    spec = base / "frontend" / "tests" / "e2e" / "fullstack.spec.ts"
    text = spec.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if 'getByLabel("问题")' not in line]
    spec.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert "Vitest/Playwright 源码结构" in failed_names(base)


def test_rejects_missing_e2e(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    (base / "frontend" / "tests" / "e2e" / "fullstack.spec.ts").unlink()
    assert "文件齐全" in failed_names(base)


def test_rejects_latest_version(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    pkg = base / "frontend" / "package.json"
    text = pkg.read_text(encoding="utf-8").replace("^5.6.0", "latest")
    pkg.write_text(text, encoding="utf-8")
    assert "Vitest/Playwright 源码结构" in failed_names(base)


def test_rejects_websocket_implementation(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    server = base / "mock_server.py"
    server.write_text(
        server.read_text(encoding="utf-8") + "\n# new WebSocket(url)\n", encoding="utf-8"
    )
    assert "无 WebSocket 实现" in failed_names(base)


def test_rejects_missing_accessibility_item(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    a11y = base / "ACCESSIBILITY_CHECKLIST.md"
    a11y.write_text(a11y.read_text(encoding="utf-8").replace("键盘", "输入"), encoding="utf-8")
    assert "可访问性/评审清单与边界" in failed_names(base)


def test_rejects_secret_pattern(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    env_ts = base / "frontend" / "src" / "env.ts"
    env_ts.write_text('const leaked = "sk-abcdefghijklmnopqrstuvwxyz123456";\n', encoding="utf-8")
    assert "环境变量与 .env 边界" in failed_names(base)


def test_fullstack_spec_has_one_flow() -> None:
    spec = (BASE_DIR / "frontend" / "tests" / "e2e" / "fullstack.spec.ts").read_text(
        encoding="utf-8"
    )
    assert spec.count("test(") == 1
