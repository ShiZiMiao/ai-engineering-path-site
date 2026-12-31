"""A8 离线组件与类型副本检查（Python 标准库）。

说明：这是文本级离线检查，不是 TypeScript/JSX 编译器、不是 ESLint、不执行组件、不渲染 DOM，
不等于 `tsc --noEmit`，也不代表构建已完成。它检查：文件齐全、组件/页面结构与安全渲染约定、
A7 类型副本比对（文本一致 + props-types 只增可选字段）、hooks 清理、路径白名单、
fixtures 数据口径、Vue 对照标记与静态配置。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

REQUIRED_FILES = (
    "src/App.tsx",
    "src/main.tsx",
    "src/types/types.ts",
    "src/types/api-types.ts",
    "src/types/form-types.ts",
    "src/types/props-types.ts",
    "src/types/view-state.ts",
    "src/api/client.ts",
    "src/api/endpoints.ts",
    "src/api/fixtures.ts",
    "src/api/guards.ts",
    "src/hooks/useApi.ts",
    "src/hooks/useItems.ts",
    "src/hooks/useConsultation.ts",
    "src/hooks/useJobEvents.ts",
    "src/routes/routes.ts",
    "src/routes/Router.tsx",
    "src/components/ItemList.tsx",
    "src/components/StatusBadge.tsx",
    "src/components/ErrorBanner.tsx",
    "src/components/StateView.tsx",
    "src/pages/ItemsPage.tsx",
    "src/pages/ItemDetailPage.tsx",
    "src/pages/ConsultPage.tsx",
    "src/pages/JobPage.tsx",
    "src/pages/NotFoundPage.tsx",
    "vue-reference/ItemList.vue",
    "vue-reference/useItems.ts",
    "fixtures/items.json",
    "fixtures/consult.json",
    "fixtures/errors.json",
    "fixtures/job-events.jsonl",
    "tsconfig.json",
    "package.json",
)

COPY_PAIRS = (
    ("src/types/types.ts", "types.ts"),
    ("src/types/api-types.ts", "api-types.ts"),
    ("src/types/form-types.ts", "form-types.ts"),
)

A5_PATH_HEADS = ("items", "consultations", "escalations", "jobs", "me", "auth")

INTERFACE_RE = re.compile(r"export interface (\w+)\s*\{([^}]*)\}", re.DOTALL)
FIELD_RE = re.compile(r"^\s*(\w+)(\?)?\s*:\s*(.+?)$")
BARE_ANY_RE = re.compile(r"(?<![A-Za-z0-9_\"'])any(?![A-Za-z0-9_\"'])")
EXTERNAL_URL_RE = re.compile(r"https?://")
API_PATH_RE = re.compile(r"/api/v1/[A-Za-z0-9_/${}.\-]*")
PATH_TEMPLATE_RE = re.compile(r"\$\{[^}]*\}")
COMPONENT_EXPORT_RE = re.compile(r"export function ([A-Z]\w*)\s*(?:<[^>]*>)?\s*\(")
CLASS_COMPONENT_RE = re.compile(r"class\s+\w+\s+extends\s+(?:React\.)?(?:Pure)?Component")
USE_EFFECT_RE = re.compile(
    r"useEffect\(\s*\(\)\s*=>\s*\{(.*?)\n  \}, \[(.*?)\]\)",
    re.DOTALL,
)
DANGEROUS_RE = re.compile(r"dangerouslySetInnerHTML|innerHTML|eval\(|new Function")
MAP_JSX_RE = re.compile(r"map\(\([^)]*\)\s*=>\s*\(?\s*<")

VIEW_STATUS_TOKENS = (
    'status: "idle"',
    'status: "loading"',
    'status: "success"',
    'status: "empty"',
    'status: "error"',
    'status: "cancelled"',
)


def strip_comment_lines(text: str) -> str:
    kept: list[str] = []
    for line in text.splitlines():
        if line.strip().startswith("//"):
            continue
        kept.append(line)
    return "\n".join(kept)


def normalize_for_compare(text: str) -> list[str]:
    """去掉整行注释与空行，保留其余文本，用于 A7 副本比对。"""
    lines: list[str] = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("//"):
            continue
        lines.append(raw.rstrip())
    return lines


def parse_interfaces(text: str) -> dict[str, dict[str, str]]:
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


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def run_checks(
    base_dir: Path = BASE_DIR, reference_dir: Path | None = None
) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, bool(ok), detail))

    a07_dir = reference_dir if reference_dir is not None else base_dir.parent / "a07"

    # 1) 文件齐全
    src_files: dict[str, str] = {}
    for rel in sorted(set(REQUIRED_FILES)):
        path = base_dir / rel
        exists = path.is_file()
        check(f"文件存在：{rel}", exists)
        if exists:
            src_files[rel] = path.read_text(encoding="utf-8")

    tsx_files = {rel: text for rel, text in src_files.items() if rel.endswith(".tsx")}
    src_all = "\n".join(text for rel, text in src_files.items() if rel.startswith("src/"))

    # 2) 组件与 JSX 结构
    for rel, text in sorted(tsx_files.items()):
        if rel == "src/main.tsx":
            check(f"{rel} 挂载根组件 App", "createRoot(" in text and "<App />" in text)
            continue
        if rel == "src/App.tsx":
            check(f"{rel} 导出根组件 App", "export function App(" in text)
            continue
        exports = COMPONENT_EXPORT_RE.findall(text)
        check(f"{rel} 有首字母大写的 export function 组件", len(exports) > 0)
        check(f"{rel} 无 class 组件", not CLASS_COMPONENT_RE.search(text))
    check("组件/页面 TSX 文件齐全（≥11 个）", len(tsx_files) >= 11)
    for rel, text in sorted(tsx_files.items()):
        if MAP_JSX_RE.search(text):
            check(f"{rel} 列表渲染使用 key=", "key=" in text)
    check("全部源码无原始 HTML 注入/eval/new Function", not DANGEROUS_RE.search(src_all))
    check("全部源码无外部 http(s) 资源引用", not EXTERNAL_URL_RE.search(src_all))
    check("全部源码无裸 any", not BARE_ANY_RE.search(strip_comment_lines(src_all)))
    check("全部源码不写 as ItemOut 硬转", "as ItemOut" not in src_all)

    # 3) 类型副本比对（A7 只读副本）
    for rel, a07_name in COPY_PAIRS:
        a8_text = src_files.get(rel, "")
        a07_text = read_text(a07_dir / a07_name)
        if not a07_text:
            check(f"{rel} 与 A7 {a07_name} 文本一致（忽略来源注释）", False, "未找到 A7 参照文件")
            continue
        same = normalize_for_compare(a8_text) == normalize_for_compare(a07_text)
        check(f"{rel} 与 A7 {a07_name} 文本一致（忽略来源注释）", same)
    props_a8 = parse_interfaces(src_files.get("src/types/props-types.ts", ""))
    props_a7 = parse_interfaces(read_text(a07_dir / "props-types.ts"))
    props_ok = bool(props_a7)
    detail_parts: list[str] = []
    for name, fields in props_a7.items():
        actual = props_a8.get(name)
        if actual is None:
            props_ok = False
            detail_parts.append(f"缺接口 {name}")
            continue
        for field, decl in fields.items():
            if actual.get(field) != decl:
                props_ok = False
                detail_parts.append(f"{name}.{field} 原字段被改")
        for field, decl in actual.items():
            if field not in fields and not decl.startswith("?"):
                props_ok = False
                detail_parts.append(f"{name}.{field} 新增字段不是可选")
    check(
        "props-types.ts 保留 A7 三个接口原字段、只增可选字段",
        props_ok,
        "；".join(detail_parts),
    )
    props_text = src_files.get("src/types/props-types.ts", "")
    check("props-types.ts 文件头标注与 A7 的差异", "差异" in props_text)
    check(
        "view-state.ts 有 ViewState<T> 六个状态",
        all(token in src_files.get("src/types/view-state.ts", "") for token in VIEW_STATUS_TOKENS),
    )
    api_types_text = src_files.get("src/types/api-types.ts", "")
    check(
        "ApiResult<T> 四分支齐全（A7 副本）",
        '"cancelled" in result' in api_types_text and '"networkError" in result' in api_types_text,
    )

    # 4) hooks 与清理
    hooks_text = "\n".join(
        text
        for rel, text in src_files.items()
        if rel.startswith("src/hooks/") or rel.startswith("src/routes/")
    )
    for rel, text in sorted(src_files.items()):
        if "useEffect(" not in text:
            continue
        bodies = USE_EFFECT_RE.findall(text)
        effect_count = text.count("useEffect(")
        check(
            f"{rel} 每个 useEffect 都带依赖数组与清理 return",
            bool(bodies) and len(bodies) == effect_count,
        )
        for body, _deps in bodies:
            check(f"{rel} 的 useEffect 清理函数返回函数", "return () =>" in body)
    check(
        "src/hooks 使用 AbortController 并在清理中 abort()",
        "AbortController" in hooks_text and ".abort()" in hooks_text,
    )
    job_events_text = src_files.get("src/hooks/useJobEvents.ts", "")
    check(
        "useJobEvents.ts 使用 EventSource 并调用 close()",
        "EventSource" in job_events_text and ".close()" in job_events_text,
    )
    check(
        "useJobEvents.ts 收到 [DONE] 或终态关闭 EventSource",
        '"[DONE]"' in job_events_text and "TERMINAL_STATUSES" in job_events_text,
    )
    react_imports = [rel for rel, text in src_files.items() if 'from "react"' in text]
    check("多个源文件从 react 导入 hooks", len(react_imports) >= 4)
    check(
        "useState/useEffect/useRef 均被使用",
        all(token in src_all for token in ("useState<", "useEffect(", "useRef<")),
    )
    fetch_files = sorted(
        rel for rel, text in src_files.items() if rel.startswith("src/") and "fetch(" in text
    )
    check("fetch( 只出现在 src/api/client.ts", fetch_files == ["src/api/client.ts"])
    client_text = src_files.get("src/api/client.ts", "")
    check(
        'client.ts 使用 credentials: "same-origin" 且支持 AbortSignal',
        'credentials: "same-origin"' in client_text and "AbortSignal" in client_text,
    )
    check(
        "client.ts 读取 Retry-After 并写入 retry_after",
        'headers.get("Retry-After")' in client_text and "retry_after: retryAfter" in client_text,
    )
    check(
        "client.ts 401 区分未登录与会话过期提示",
        "请先登录" in client_text and "会话已失效，请重新登录" in client_text,
    )
    check(
        "401 统一处理已接线：client.ts 暴露 setUnauthorizedHandler/setSessionPresent，App.tsx 挂载并设置",
        all(
            token in client_text
            for token in (
                "export function setUnauthorizedHandler",
                "export function setSessionPresent",
                "unauthorizedHandler !==",
            )
        )
        and "setUnauthorizedHandler((hadSession) =>" in src_files.get("src/App.tsx", "")
        and "setSessionPresent(hasSession)" in src_files.get("src/App.tsx", ""),
    )
    check("client.ts 用守卫确认响应而非 as 硬转", "guard(data)" in client_text)

    # 5) 契约与数据口径
    paths = API_PATH_RE.findall(src_all)
    bad_paths = []
    for raw_path in paths:
        normalized = PATH_TEMPLATE_RE.sub("", raw_path).rstrip("/")
        parts = normalized.split("/")
        version = parts[2] if len(parts) > 2 else ""
        head = parts[3] if len(parts) > 3 else ""
        if version != "v1" or head not in A5_PATH_HEADS:
            bad_paths.append(raw_path)
    check("源码中的 /api/v1/ 路径均在 A5 白名单内", not bad_paths, ",".join(sorted(set(bad_paths))))
    check("源码不含 /api/v2 或未知接口前缀", "/api/v2" not in src_all)
    endpoints_text = src_files.get("src/api/endpoints.ts", "")
    check(
        "endpoints.ts 含 A5 全部路径常量",
        all(
            token in endpoints_text
            for token in (
                "/api/v1/items",
                "/api/v1/consultations",
                "/api/v1/escalations",
                "/api/v1/jobs/",
                "/api/v1/me",
                "/api/v1/auth/session",
                "/api/v1/auth/logout",
            )
        ),
    )
    check(
        "endpoints.ts 三个参数化路径都用 encodeURIComponent",
        endpoints_text.count("encodeURIComponent(") >= 3,
    )
    check(
        "源码无 localStorage/sessionStorage、无 token= 拼 URL",
        "localStorage" not in src_all
        and "sessionStorage" not in src_all
        and "token=" not in src_all,
    )
    routes_text = src_files.get("src/routes/routes.ts", "")
    check(
        "routes.ts 路由路径为 5 条路径与 404",
        all(
            token in routes_text
            for token in ("/items", "/items/:itemId", "/consult", "/jobs/:jobId", "notFound")
        ),
    )
    check(
        "routes.ts 对下标访问做 undefined 守卫（noUncheckedIndexedAccess）",
        "pattern === undefined" in routes_text and "value === undefined" in routes_text,
    )
    check(
        "routes.ts 的 routePath 两个参数化分支都编码参数（itemId 与 jobId）",
        "encodeURIComponent(params.itemId" in routes_text
        and "encodeURIComponent(params.jobId" in routes_text,
    )
    for rel in (
        "src/components/ItemList.tsx",
        "src/components/StatusBadge.tsx",
        "src/components/ErrorBanner.tsx",
    ):
        check(
            f"{rel} 从 props-types.ts 导入 props 类型",
            'from "../types/props-types"' in src_files.get(rel, ""),
        )
    consult_page = src_files.get("src/pages/ConsultPage.tsx", "")
    consult_hook = src_files.get("src/hooks/useConsultation.ts", "")
    check(
        "ConsultPage 用 A6 表单字段并经 useConsultation 调用 validateConsultForm",
        "validateConsultForm" in consult_hook
        and "useConsultation" in consult_page
        and 'name="item_id"' in consult_page
        and 'name="question"' in consult_page,
    )
    check(
        "ConsultPage 标注教学桩回复不是模型输出",
        "教学桩回复，不是模型输出" in consult_page,
    )
    banner_text = src_files.get("src/components/ErrorBanner.tsx", "")
    check(
        "ErrorBanner 显示 429 等待提示与 request_id",
        "秒后再试" in banner_text and "request_id" in banner_text,
    )
    check(
        "ErrorBanner 显示 details 字段路径",
        "detail.loc" in banner_text and "detail.msg" in banner_text,
    )
    item_list_text = src_files.get("src/components/ItemList.tsx", "")
    check(
        "ItemList 对 price_yuan 为 null 走 === null 分支并显示面议",
        "item.price_yuan === null" in item_list_text and "面议" in item_list_text,
    )
    check(
        "ItemDetailPage 用 ITEM_ID_PATTERN 做格式提前提示",
        "ITEM_ID_PATTERN" in src_files.get("src/pages/ItemDetailPage.tsx", ""),
    )
    consult_text = src_files.get("src/hooks/useConsultation.ts", "")
    check(
        "useConsultation 在组件卸载时通过 useEffect 清理 abort()",
        "useEffect(" in consult_text
        and "return () => {" in consult_text
        and "controllerRef.current?.abort()" in consult_text,
    )
    fixtures_text = src_files.get("src/api/fixtures.ts", "")
    check(
        "fixtures.ts 导出四个转换函数且用 parseSseFrame（不读文件）",
        all(
            token in fixtures_text
            for token in (
                "export function loadItemsFromFixture",
                "export function loadConsultationFromFixture",
                "export function loadErrorFromFixture",
                "export function loadJobEventsFromFixture",
                "parseSseFrame",
            )
        )
        and "readFile" not in fixtures_text
        and "fetch(" not in fixtures_text,
    )

    # fixtures 口径
    items_fixture_path = base_dir / "fixtures" / "items.json"
    if items_fixture_path.is_file():
        items_fixture = json.loads(items_fixture_path.read_text(encoding="utf-8"))
        data = items_fixture.get("data", [])
        ids = [entry.get("item_id") for entry in data]
        check("fixtures/items.json 只有 SP001–SP008", ids == [f"SP{i:03d}" for i in range(1, 9)])
        by_id = {entry.get("item_id"): entry for entry in data}
        sp007 = by_id.get("SP007", {}).get("price_yuan", "missing")
        check("fixtures/items.json 中 SP007 的 price_yuan 为 null", sp007 is None)
        check("fixtures/items.json 不含 SP999", "SP999" not in json.dumps(data, ensure_ascii=False))
        check("fixtures/items.json 标注构造夹具", "构造夹具" in items_fixture.get("note", ""))
    consult_path = base_dir / "fixtures" / "consult.json"
    if consult_path.is_file():
        consult_fixture = json.loads(consult_path.read_text(encoding="utf-8"))
        check("fixtures/consult.json 的 stub 为 true", consult_fixture["data"].get("stub") is True)
        check("fixtures/consult.json 标注教学桩", "教学桩" in consult_fixture.get("note", ""))
    errors_path = base_dir / "fixtures" / "errors.json"
    if errors_path.is_file():
        errors_fixture = json.loads(errors_path.read_text(encoding="utf-8"))
        err429 = errors_fixture.get("error_429", {})
        check(
            "fixtures/errors.json 的 429 摘要含 Retry-After 响应头",
            err429.get("status") == 429 and err429.get("headers", {}).get("Retry-After") == "2",
        )
        err422 = errors_fixture.get("error_422", {})
        check(
            "fixtures/errors.json 的 422 错误信封含 details",
            bool(err422.get("body", {}).get("error", {}).get("details")),
        )
        err401 = errors_fixture.get("error_401", {})
        check(
            "fixtures/errors.json 的 401 错误信封为 unauthenticated",
            err401.get("body", {}).get("error", {}).get("code") == "unauthenticated",
        )
    events_path = base_dir / "fixtures" / "job-events.jsonl"
    if events_path.is_file():
        events_text = events_path.read_text(encoding="utf-8")
        check("fixtures/job-events.jsonl 含 [DONE]", "[DONE]" in events_text)
        check(
            "fixtures/job-events.jsonl 含 retrying 与 wait_ms",
            "retrying" in events_text and "wait_ms" in events_text,
        )
        check("fixtures/job-events.jsonl 含终态 succeeded", '"succeeded"' in events_text)

    # 6) Vue 对照（只看标记，不查语义）
    vue_dir = base_dir / "vue-reference"
    vue_files = (
        sorted(path.name for path in vue_dir.rglob("*") if path.is_file())
        if vue_dir.is_dir()
        else []
    )
    check("vue-reference/ 文件数不超过 3", 0 < len(vue_files) <= 3, ", ".join(vue_files))
    vue_sfc = src_files.get("vue-reference/ItemList.vue", "")
    check(
        "vue-reference/ItemList.vue 含 script setup、defineProps 与 computed(",
        '<script setup lang="ts">' in vue_sfc
        and "defineProps<" in vue_sfc
        and "computed(" in vue_sfc,
    )
    vue_ts = src_files.get("vue-reference/useItems.ts", "")
    check(
        "vue-reference/useItems.ts 含 ref<、computed(、watch( 与 onUnmounted(",
        all(token in vue_ts for token in ("ref<", "computed(", "watch(", "onUnmounted(")),
    )
    check(
        "vue-reference/ 标注对照参考、不运行、不构建、不验收",
        all("对照参考" in text and "不运行、不构建、不验收" in text for text in (vue_sfc, vue_ts)),
    )
    check("vue-reference/ 不写 v-html", all("v-html" not in text for text in (vue_sfc, vue_ts)))

    # 7) 静态配置
    tsconfig_text = src_files.get("tsconfig.json", "")
    check("tsconfig.json 启用 jsx: react-jsx", '"jsx": "react-jsx"' in tsconfig_text)
    check("tsconfig.json 启用 strict", '"strict": true' in tsconfig_text)
    check("tsconfig.json 启用 noEmit", '"noEmit": true' in tsconfig_text)
    package_text = src_files.get("package.json", "")
    check("package.json 不写 latest 版本", '"latest"' not in package_text)
    check(
        "package.json 固定主版本（react / typescript）",
        bool(re.search(r'"react":\s*"\^\d', package_text))
        and bool(re.search(r'"typescript":\s*"\^\d', package_text)),
    )
    check("package.json 有 typecheck 脚本", '"typecheck": "tsc --noEmit"' in package_text)
    check(
        "未提交 node_modules/ 与 package-lock.json",
        not (base_dir / "node_modules").exists() and not (base_dir / "package-lock.json").exists(),
    )

    return results


def main_checks_text() -> str:
    return (
        "A8 check_components：离线文本级检查，不是 TypeScript/JSX 编译器、不是 ESLint、"
        "不执行组件、不渲染 DOM；tsc/构建是否运行见 RUNS.md。"
    )
