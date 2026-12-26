"""A8 离线测试：离线组件/类型副本检查的正反例与 fixture 口径。

不依赖 Node/React/tsc：测试检查 check_components.py 的文本级行为，不是 TypeScript/JSX 编译器。
跨章对照只读 A7 类型文件与 A5 事实/端点，找不到时跳过并标原因。
"""

from __future__ import annotations

import ast
import json
import shutil
from pathlib import Path

import pytest

from check_components import BASE_DIR, parse_interfaces, run_checks

COPY_DIRS = ("src", "vue-reference", "fixtures")


def copy_project(tmp_path: Path, reference_dir: Path | None = None) -> Path:
    target = tmp_path / "a08"
    target.mkdir()
    for name in ("tsconfig.json", "package.json", "main.py", "check_components.py"):
        shutil.copy2(BASE_DIR / name, target / name)
    for dirname in COPY_DIRS:
        shutil.copytree(BASE_DIR / dirname, target / dirname)
    source_a07 = reference_dir if reference_dir is not None else BASE_DIR.parent / "a07"
    ref = tmp_path / "a07"
    ref.mkdir()
    for name in ("types.ts", "api-types.ts", "form-types.ts", "props-types.ts"):
        if (source_a07 / name).is_file():
            shutil.copy2(source_a07 / name, ref / name)
    return target


def failed_names(base_dir: Path, reference_dir: Path | None = None) -> list[str]:
    return [name for name, ok, _ in run_checks(base_dir, reference_dir) if not ok]


def test_checks_all_pass_on_project() -> None:
    assert failed_names(BASE_DIR) == []


def test_copy_matches_a07_types() -> None:
    a07 = BASE_DIR.parent / "a07"
    if not (a07 / "types.ts").is_file():
        pytest.skip("未找到 A7 类型文件，跳过副本比对")
    for a08_name, a07_name in (
        ("src/types/types.ts", "types.ts"),
        ("src/types/api-types.ts", "api-types.ts"),
        ("src/types/form-types.ts", "form-types.ts"),
    ):
        a8_lines = [
            line.rstrip()
            for line in (BASE_DIR / a08_name).read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("//")
        ]
        a7_lines = [
            line.rstrip()
            for line in (a07 / a07_name).read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("//")
        ]
        assert a8_lines == a7_lines, a08_name


def test_props_types_only_adds_optional_fields() -> None:
    a07 = BASE_DIR.parent / "a07"
    if not (a07 / "props-types.ts").is_file():
        pytest.skip("未找到 A7 props-types.ts，跳过对照")

    a7_models = parse_interfaces((a07 / "props-types.ts").read_text(encoding="utf-8"))
    a8_models = parse_interfaces(
        (BASE_DIR / "src/types/props-types.ts").read_text(encoding="utf-8")
    )
    for name, fields in a7_models.items():
        assert name in a8_models, name
        for field, decl in fields.items():
            assert a8_models[name].get(field) == decl, f"{name}.{field}"
    for name, fields in a8_models.items():
        for field, decl in fields.items():
            if field not in a7_models.get(name, {}):
                assert decl.startswith("?"), f"{name}.{field} 新增字段必须可选"


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def test_broken_copy_types_field_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/types/types.ts"
    text = path.read_text(encoding="utf-8")
    _write(path, text.replace('"viewer" | "support" | "admin"', '"viewer" | "admin"', 1))
    assert "src/types/types.ts 与 A7 types.ts 文本一致（忽略来源注释）" in failed_names(project)


def test_broken_copy_api_field_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/types/api-types.ts"
    text = path.read_text(encoding="utf-8")
    _write(path, text.replace("price_yuan: number | null;", "price_yuan: number;", 1))
    assert "src/types/api-types.ts 与 A7 api-types.ts 文本一致（忽略来源注释）" in failed_names(
        project
    )


def test_broken_copy_form_field_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/types/form-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("question: string;", "question?: string;", 1), encoding="utf-8")
    assert "src/types/form-types.ts 与 A7 form-types.ts 文本一致（忽略来源注释）" in failed_names(
        project
    )


def test_props_original_field_change_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/types/props-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("items: ItemOut[];", "items: string[];", 1), encoding="utf-8")
    assert "props-types.ts 保留 A7 三个接口原字段、只增可选字段" in failed_names(project)


def test_props_new_optional_field_passes(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/types/props-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace(
            "  loading: boolean;\n  onSelect?: (itemId: string) => void;",
            "  loading: boolean;\n  onSelect?: (itemId: string) => void;\n  emptyText?: string;",
            1,
        ),
        encoding="utf-8",
    )
    failed = failed_names(project)
    assert "props-types.ts 保留 A7 三个接口原字段、只增可选字段" not in failed


def test_props_new_required_field_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/types/props-types.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace(
            "  loading: boolean;\n  onSelect?: (itemId: string) => void;",
            "  loading: boolean;\n  emptyText: string;\n  onSelect?: (itemId: string) => void;",
            1,
        ),
        encoding="utf-8",
    )
    assert "props-types.ts 保留 A7 三个接口原字段、只增可选字段" in failed_names(project)


def test_missing_key_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/components/ItemList.tsx"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(" key={item.item_id}", "", 1), encoding="utf-8")
    assert "src/components/ItemList.tsx 列表渲染使用 key=" in failed_names(project)


def test_inner_html_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/components/ItemList.tsx"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text + '\nexport const Raw = () => <div dangerouslySetInnerHTML={{ __html: "x" }} />;\n',
        encoding="utf-8",
    )
    failed = failed_names(project)
    assert "全部源码无原始 HTML 注入/eval/new Function" in failed


def test_use_effect_missing_cleanup_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/hooks/useApi.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("    return () => {", "    void (() => {", 1), encoding="utf-8")
    failed = failed_names(project)
    assert "src/hooks/useApi.ts 的 useEffect 清理函数返回函数" in failed


def test_event_source_no_close_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/hooks/useJobEvents.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("source.close();", "void source;"), encoding="utf-8")
    failed = failed_names(project)
    assert "useJobEvents.ts 使用 EventSource 并调用 close()" in failed


def test_bare_any_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/api/client.ts"
    text = path.read_text(encoding="utf-8")
    path.write_text(text + "\nexport const bad: any = 1;\n", encoding="utf-8")
    assert "全部源码无裸 any" in failed_names(project)


def test_path_outside_a5_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/api/endpoints.ts"
    text = path.read_text(encoding="utf-8")
    _write(path, text.replace('items: "/api/v1/items",', 'items: "/api/v2/items",', 1))
    failed = failed_names(project)
    assert "源码不含 /api/v2 或未知接口前缀" in failed


def test_token_in_local_storage_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/api/client.ts"
    text = path.read_text(encoding="utf-8")
    _write(path, text + "\nexport const leaked = localStorage.getItem('token');\n")
    assert "源码无 localStorage/sessionStorage、无 token= 拼 URL" in failed_names(project)


def test_as_item_out_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/api/client.ts"
    text = path.read_text(encoding="utf-8")
    _write(path, text + "\nexport const hardCoded = (null as unknown) as ItemOut;\n")
    assert "全部源码不写 as ItemOut 硬转" in failed_names(project)


def test_sp999_in_items_fixture_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "fixtures/items.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    extra = dict(data["data"][0], item_id="SP999")
    data["data"].append(extra)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    failed = failed_names(project)
    assert "fixtures/items.json 只有 SP001–SP008" in failed


def test_sp007_non_null_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "fixtures/items.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for entry in data["data"]:
        if entry["item_id"] == "SP007":
            entry["price_yuan"] = 0
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert "fixtures/items.json 中 SP007 的 price_yuan 为 null" in failed_names(project)


def test_latest_version_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "package.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["devDependencies"]["typescript"] = "latest"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert "package.json 不写 latest 版本" in failed_names(project)


def test_tsconfig_jsx_required(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "tsconfig.json"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace('"jsx": "react-jsx"', '"jsx": "preserve"'), encoding="utf-8")
    assert "tsconfig.json 启用 jsx: react-jsx" in failed_names(project)


def test_consultation_unmount_cleanup_removed_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/hooks/useConsultation.ts"
    text = path.read_text(encoding="utf-8")
    block = (
        "  useEffect(() => {\n"
        "    return () => {\n"
        "      controllerRef.current?.abort();\n"
        "      controllerRef.current = null;\n"
        "    };\n"
        "  }, []);\n"
    )
    _write(path, text.replace(block, "", 1))
    assert "useConsultation 在组件卸载时通过 useEffect 清理 abort()" in failed_names(project)


def test_job_events_fixture_loader_required(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/api/fixtures.ts"
    text = path.read_text(encoding="utf-8")
    _write(
        path,
        text.replace(
            "export function loadJobEventsFromFixture",
            "export function loadJobFrames",
            1,
        ),
    )
    assert "fixtures.ts 导出四个转换函数且用 parseSseFrame（不读文件）" in failed_names(project)


def test_unauthorized_wiring_removed_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/App.tsx"
    text = path.read_text(encoding="utf-8")
    _write(
        path,
        text.replace(
            "setUnauthorizedHandler((hadSession) => {",
            "void ((hadSession) => {",
            1,
        ),
    )
    assert (
        "401 统一处理已接线：client.ts 暴露 setUnauthorizedHandler/setSessionPresent，App.tsx 挂载并设置"
        in failed_names(project)
    )


def test_routes_undefined_guard_removed_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/routes/routes.ts"
    text = path.read_text(encoding="utf-8")
    guard = (
        "      if (pattern === undefined || value === undefined) {\n"
        "        matched = false;\n"
        "        break;\n"
        "      }\n"
    )
    _write(path, text.replace(guard, "", 1))
    assert "routes.ts 对下标访问做 undefined 守卫（noUncheckedIndexedAccess）" in failed_names(
        project
    )


def test_route_path_single_branch_encoding_removed_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/routes/routes.ts"
    text = path.read_text(encoding="utf-8")
    _write(
        path,
        text.replace(
            'return `/jobs/${encodeURIComponent(params.jobId ?? "")}`;',
            'return `/jobs/${params.jobId ?? ""}`;',
            1,
        ),
    )
    assert "routes.ts 的 routePath 两个参数化分支都编码参数（itemId 与 jobId）" in failed_names(
        project
    )


def test_missing_required_file_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    (project / "src/components/StatusBadge.tsx").unlink()
    assert "文件存在：src/components/StatusBadge.tsx" in failed_names(project)


def test_item_list_null_branch_removed_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/components/ItemList.tsx"
    text = path.read_text(encoding="utf-8")
    _write(
        path,
        text.replace(
            'return item.price_yuan === null ? "面议" : `${item.price_yuan} 元`;',
            'return "面议";',
            1,
        ),
    )
    assert "ItemList 对 price_yuan 为 null 走 === null 分支并显示面议" in failed_names(project)


def test_props_import_removed_fails(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    path = project / "src/components/StatusBadge.tsx"
    text = path.read_text(encoding="utf-8")
    _write(
        path,
        text.replace(
            'import type { StatusBadgeProps } from "../types/props-types";',
            "type StatusBadgeProps = { status: string; label?: string };",
            1,
        ),
    )
    assert "src/components/StatusBadge.tsx 从 props-types.ts 导入 props 类型" in failed_names(
        project
    )


def test_a5_facts_agree_with_items_fixture() -> None:
    """只读解析 A5 facts.py 的商品条目，与 fixtures/items.json 对照（不修改 A5）。"""
    a5_facts = BASE_DIR.parent / "a05" / "facts.py"
    if not a5_facts.is_file():
        pytest.skip("未找到 A5 facts.py，跳过跨章对照")
    tree = ast.parse(a5_facts.read_text(encoding="utf-8"))
    products: list[dict[str, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(target, ast.Name) and target.id == "PRODUCTS" for target in targets):
                value = ast.literal_eval(node.value)
                products = [dict(entry) for entry in value]
    assert len(products) == 8
    fixture = json.loads((BASE_DIR / "fixtures/items.json").read_text(encoding="utf-8"))
    fixture_ids = [entry["item_id"] for entry in fixture["data"]]
    product_ids = [entry["item_id"] for entry in products]
    assert fixture_ids == product_ids
    for fixture_entry, product in zip(fixture["data"], products):
        for key in ("item_id", "title", "price", "condition", "category"):
            assert fixture_entry[key] == product[key], (fixture_entry["item_id"], key)


def test_a5_endpoints_agree_with_endpoints_ts() -> None:
    """只读检查 A5 app.py 中出现的 /api/v1/ 路径前缀，是否都在 A8 常量/白名单口径内。"""
    a5_app = BASE_DIR.parent / "a05" / "app.py"
    if not a5_app.is_file():
        pytest.skip("未找到 A5 app.py，跳过端点对照")
    app_text = a5_app.read_text(encoding="utf-8")
    for token in (
        "/api/v1/items",
        "/api/v1/consultations",
        "/api/v1/escalations",
        "/api/v1/jobs/",
        "/api/v1/me",
        "/api/v1/auth/session",
        "/api/v1/auth/logout",
    ):
        assert token in app_text, token
    endpoints_text = (BASE_DIR / "src/api/endpoints.ts").read_text(encoding="utf-8")
    for token in (
        "/api/v1/items",
        "/api/v1/consultations",
        "/api/v1/escalations",
        "/api/v1/jobs/",
        "/api/v1/me",
        "/api/v1/auth/session",
        "/api/v1/auth/logout",
    ):
        assert token in endpoints_text, token


def test_form_fields_match_a6_forms() -> None:
    html_path = BASE_DIR.parent / "a06" / "static" / "index.html"
    if not html_path.is_file():
        pytest.skip("未找到 A6 index.html，跳过表单字段对照")
    html = html_path.read_text(encoding="utf-8")
    for field in ("username", "password", "item_id", "question", "reason"):
        assert f'name="{field}"' in html
    consult_page = (BASE_DIR / "src/pages/ConsultPage.tsx").read_text(encoding="utf-8")
    assert 'name="item_id"' in consult_page
    assert 'name="question"' in consult_page
