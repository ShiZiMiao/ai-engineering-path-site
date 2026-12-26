"""A9 全栈联调离线检查（Python 标准库，文本/结构级）。

说明：这是文本与结构级离线检查，不是 TypeScript 编译器、不是 Vitest/Playwright 测试运行器、
不是 axe 扫描、不启动真实浏览器，也不等于真实 CORS 浏览器走查已通过。
它检查：文件齐全、A5 契约只读对照（ast 读 schemas.py 字段、正则提取 app.py 路由）、
CORS 配置、鉴权/存储口径、上传校验与不落盘、环境变量、Vitest/Playwright 源码结构、
可访问性/代码评审清单、无 WebSocket 实现、无密钥样式串。
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = BASE_DIR / "fixtures"
FRONTEND_DIR = BASE_DIR / "frontend"

REQUIRED_FILES = (
    "config.py",
    "cors.py",
    "upload.py",
    "mock_server.py",
    "main.py",
    "check_integration.py",
    "fixtures/api-contract.json",
    "fixtures/cors_config.json",
    "fixtures/items.json",
    "fixtures/upload_cases.json",
    "tests/test_a09.py",
    "tests/test_mock_api.py",
    "frontend/package.json",
    "frontend/tsconfig.json",
    "frontend/vitest.config.ts",
    "frontend/playwright.config.ts",
    "frontend/src/env.ts",
    "frontend/src/auth.ts",
    "frontend/src/upload.ts",
    "frontend/src/contract.ts",
    "frontend/tests/unit/env.test.ts",
    "frontend/tests/unit/auth.test.ts",
    "frontend/tests/unit/upload.test.ts",
    "frontend/tests/unit/contract.test.ts",
    "frontend/tests/unit/client.test.ts",
    "frontend/tests/unit/components.test.tsx",
    "frontend/tests/e2e/fullstack.spec.ts",
    "frontend/src/a8/types/types.ts",
    "frontend/src/a8/types/api-types.ts",
    "frontend/src/a8/types/form-types.ts",
    "frontend/src/a8/types/props-types.ts",
    "frontend/src/a8/types/view-state.ts",
    "frontend/src/a8/api/endpoints.ts",
    "frontend/src/a8/api/guards.ts",
    "frontend/src/a8/api/client.ts",
    "frontend/src/a8/components/ItemList.tsx",
    "frontend/src/a8/components/StatusBadge.tsx",
    "frontend/src/a8/components/ErrorBanner.tsx",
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

FRONTEND_SRC_FILES = (
    "frontend/src/env.ts",
    "frontend/src/auth.ts",
    "frontend/src/upload.ts",
    "frontend/src/contract.ts",
)

# 计划对照的 A5 模型字段（只读期望：与 a05/schemas.py 逐模型比对）
CONTRACT_MODELS = (
    "ItemOut",
    "ConsultationRequest",
    "ConsultationResponse",
    "TokenRequest",
    "TokenResponse",
    "SessionRequest",
    "SessionResponse",
    "Principal",
    "LogoutResponse",
    "EscalationRequest",
    "JobAccepted",
    "JobOut",
    "ValidationDetail",
    "ErrorDetail",
    "ErrorResponse",
)

# 计划对照的 A5 路由（方法, 路径模板）
CONTRACT_ENDPOINTS = (
    ("GET", "/healthz"),
    ("POST", "/api/v1/auth/token"),
    ("POST", "/api/v1/auth/session"),
    ("POST", "/api/v1/auth/logout"),
    ("GET", "/api/v1/me"),
    ("GET", "/api/v1/items"),
    ("GET", "/api/v1/items/{item_id}"),
    ("POST", "/api/v1/consultations"),
    ("POST", "/api/v1/escalations"),
    ("GET", "/api/v1/jobs/{job_id}"),
    ("GET", "/api/v1/jobs/{job_id}/events"),
    ("POST", "/api/v1/lab/error"),
)

SECRET_PATTERN = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
LOCAL_WRITE_PATTERN = re.compile(
    r"""open\([^)]*,\s*["'][wax]b?\+?["']|\.write_bytes\(|\.write_text\(|shutil\.(copy|move)|os\.remove\(|\.unlink\("""
)
LOCAL_STORAGE_PATTERN = re.compile(r"localStorage|sessionStorage")
URL_TOKEN_PATTERN = re.compile(r"[?&]token=|#access_token=|/token/")
WEBSOCKET_PATTERN = re.compile(
    r"new\s+WebSocket\s*\(|websockets\.|from\s+websockets|import\s+websockets"
)
WAIT_TIMEOUT_PATTERN = re.compile(r"\bwaitForTimeout\s*\(")


def _load_module(base_dir: Path, name: str) -> ModuleType | None:
    """按文件路径加载 base_dir 下的模块（执行该副本，不依赖 sys.path）。"""
    path = base_dir / f"{name}.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location(f"a09_check_{name}", path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _exists(base_dir: Path, relative: str) -> bool:
    return (base_dir / relative).is_file()


def check_files(base_dir: Path) -> tuple[bool, str]:
    missing = [name for name in REQUIRED_FILES if not _exists(base_dir, name)]
    if missing:
        return False, "缺少：" + "、".join(missing[:6])
    return True, ""


def _a05_dir(base_dir: Path) -> Path:
    return base_dir.parent / "a05"


def parse_pydantic_models(schemas_text: str) -> dict[str, list[str]]:
    """用 ast 读取 schemas.py 中的模型类与其字段名（只读，不执行）。"""
    tree = ast.parse(schemas_text)
    models: dict[str, list[str]] = {}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        fields: list[str] = []
        for stmt in node.body:
            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                fields.append(stmt.target.id)
        models[node.name] = fields
    return models


def extract_route_endpoints(app_text: str) -> list[tuple[str, str]]:
    """正则提取 app.py 中 @app.<method>("path") 的路由（只读文本，不执行）。"""
    endpoints: list[tuple[str, str]] = []
    pattern = re.compile(r'@app\.(get|post|put|delete|patch)\(\s*\n?\s*"([^"]+)"')
    for match in pattern.finditer(app_text):
        endpoints.append((match.group(1).upper(), match.group(2)))
    return endpoints


def check_contract(base_dir: Path) -> tuple[bool, str]:
    contract_path = base_dir / "fixtures" / "api-contract.json"
    if not contract_path.is_file():
        return False, "缺少 fixtures/api-contract.json"
    try:
        contract = json.loads(_read(contract_path))
    except json.JSONDecodeError:
        return False, "api-contract.json 不是合法 JSON"
    a05 = _a05_dir(base_dir)
    schemas_path = a05 / "schemas.py"
    app_path = a05 / "app.py"
    if not schemas_path.is_file() or not app_path.is_file():
        return False, "未找到 A5 schemas.py/app.py（无法对照）"
    a5_models = parse_pydantic_models(_read(schemas_path))
    contract_models: dict[str, Any] = contract.get("models", {})
    for name in CONTRACT_MODELS:
        if name not in a5_models:
            return False, f"A5 schemas.py 缺少模型 {name}（契约需更新）"
        if name not in contract_models:
            return False, f"api-contract.json 缺少模型 {name}"
        if [str(x) for x in contract_models[name]] != a5_models[name]:
            return (
                False,
                f"模型 {name} 字段不一致：契约 {contract_models[name]} 对 A5 {a5_models[name]}",
            )
    # 反向漂移：A5 新增模型而契约未登记（StrictModel 是公共基类，不是契约模型）
    a5_model_names = set(a5_models) - {"StrictModel"}
    extra_models_in_a5 = sorted(a5_model_names - set(CONTRACT_MODELS))
    if extra_models_in_a5:
        return False, f"A5 schemas.py 出现契约未登记的模型：{extra_models_in_a5[:3]}"
    extra_models_in_contract = sorted(set(contract_models) - set(CONTRACT_MODELS))
    if extra_models_in_contract:
        return False, f"契约出现未登记模型：{extra_models_in_contract[:3]}"
    a5_routes = set(extract_route_endpoints(_read(app_path)))
    contract_routes = {
        (str(item["method"]).upper(), str(item["path"]))
        for item in contract.get("endpoints", [])
        if isinstance(item, dict)
    }
    expected = set(CONTRACT_ENDPOINTS)
    missing_in_contract = sorted(expected - contract_routes)
    if missing_in_contract:
        return False, f"契约缺少路由：{missing_in_contract[:3]}"
    missing_in_a5 = sorted(expected - a5_routes)
    if missing_in_a5:
        return False, f"A5 app.py 缺少契约路由：{missing_in_a5[:3]}"
    extra_in_a5 = sorted(a5_routes - expected)
    if extra_in_a5:
        return False, f"A5 app.py 出现契约未登记的路由：{extra_in_a5[:3]}"
    extra_in_contract = sorted(contract_routes - expected)
    if extra_in_contract:
        return False, f"契约出现未登记路由：{extra_in_contract[:3]}"
    mock_only = contract.get("mock_only_endpoints", [])
    if not any("/api/v1/mock/" in str(entry) for entry in mock_only):
        return False, "契约需在 mock_only_endpoints 列出教学 mock 端点"
    if any("mock/uploads" in path for _, path in a5_routes):
        return False, "A5 app.py 不应出现 mock 上传端点（mock 只属于 a09）"
    return True, ""


def _extract_error_codes(errors_text: str) -> set[str]:
    """从 A5 代码里收集错误码字面量：AppError/build_error_response 的第二个参数、http 映射与 error_code 赋值。"""
    codes: set[str] = set()
    for pattern in (
        r'(?:AppError|build_error_response)\(\s*\d{3}\s*,\s*"([a-z_]+)"',
        r'\(\s*"([a-z_]+)"\s*,\s*"[^"]*"\s*\)',
        r'error_code\s*=\s*"([a-z_]+)"',
    ):
        for match in re.finditer(pattern, errors_text, re.DOTALL):
            codes.add(match.group(1))
    return codes


def check_contract_with_a05_sources(base_dir: Path) -> tuple[bool, str]:
    """额外扫描 A5 所有 Python 文件，确认错误码集合包含契约里列出的错误码。"""
    contract_path = base_dir / "fixtures" / "api-contract.json"
    a05 = _a05_dir(base_dir)
    if not contract_path.is_file() or not a05.is_dir():
        return False, "缺少契约或 A5 目录"
    contract = json.loads(_read(contract_path))
    found: set[str] = set()
    for py_file in a05.glob("*.py"):
        found |= _extract_error_codes(_read(py_file))
    missing = sorted(set(contract.get("error_codes", {})) - found)
    if missing:
        return False, f"A5 源码未出现错误码：{missing}"
    return True, ""


def check_cors(base_dir: Path) -> tuple[bool, str]:
    cfg_path = base_dir / "fixtures" / "cors_config.json"
    if not cfg_path.is_file():
        return False, "缺少 fixtures/cors_config.json"
    cfg = json.loads(_read(cfg_path))
    origins = cfg.get("allow_origins", [])
    if not isinstance(origins, list) or not origins:
        return False, "allow_origins 不能为空"
    if "*" in origins or any(str(o).endswith("*") for o in origins):
        return False, "allow_origins 不能使用 *"
    if cfg.get("allow_credentials") is True and "*" in origins:
        return False, "allow_credentials 与 * 不能同用"
    if any(not str(o).startswith(("http://", "https://")) for o in origins):
        return False, "allow_origins 必须以 http(s):// 开头"
    methods = cfg.get("allow_methods", [])
    for required in ("GET", "POST", "OPTIONS"):
        if required not in methods:
            return False, f"allow_methods 缺少 {required}"
    headers = [str(h).lower() for h in cfg.get("allow_headers", [])]
    for required in ("content-type", "authorization"):
        if required not in headers:
            return False, f"allow_headers 缺少 {required}"
    if "X-Request-ID" not in cfg.get("expose_headers", []) and "Retry-After" not in cfg.get(
        "expose_headers", []
    ):
        return False, "expose_headers 至少应包含 X-Request-ID 或 Retry-After"
    cors_text = _read(base_dir / "cors.py") if _exists(base_dir, "cors.py") else ""
    for marker in ("preflight_headers", "actual_headers"):
        if marker not in cors_text:
            return False, f"cors.py 缺少 {marker}"
    # 行为检查（不是全文子串）：实际调用 cors.py 的纯函数，删掉 Vary/Allow-Origin 响应头就会失败
    try:
        cors_module = _load_module(base_dir, "cors")
        if cors_module is None:
            return False, "cors.py 不存在，无法加载"
        allowed_origin = origins[0]
        preflight = cors_module.preflight_headers(
            allowed_origin, "POST", "content-type, authorization", cfg
        )
        if not isinstance(preflight, dict):
            return False, "preflight_headers 对允许来源返回了 None"
        for key in (
            "Access-Control-Allow-Origin",
            "Access-Control-Allow-Methods",
            "Access-Control-Allow-Headers",
            "Access-Control-Allow-Credentials",
            "Access-Control-Max-Age",
        ):
            if key not in preflight:
                return False, f"preflight_headers 未返回 {key}"
        if preflight.get("Access-Control-Allow-Origin") != allowed_origin:
            return False, "preflight_headers 未回显允许来源"
        if "Vary" not in preflight or "Origin" not in str(preflight["Vary"]):
            return False, "preflight_headers 缺少 Vary: Origin"
        actual = cors_module.actual_headers(allowed_origin, cfg)
        if actual.get("Access-Control-Allow-Origin") != allowed_origin:
            return False, "actual_headers 未回显允许来源"
        if "Vary" not in actual or "Origin" not in str(actual["Vary"]):
            return False, "actual_headers 缺少 Vary: Origin"
        denied = cors_module.actual_headers("http://127.0.0.1:9999", cfg)
        if "Access-Control-Allow-Origin" in denied:
            return False, "拒绝来源不应返回 Access-Control-Allow-Origin"
        if "Vary" not in denied:
            return False, "拒绝来源仍需返回 Vary: Origin"
        denied_preflight = cors_module.preflight_headers(
            "http://127.0.0.1:9999", "POST", "content-type", cfg
        )
        if denied_preflight is not None:
            return False, "不允许来源的预检应返回 None"
    except Exception as exc:  # 行为检查异常一律 FAIL
        return False, f"CORS 行为检查异常：{type(exc).__name__}: {exc}"
    return True, ""


def check_env(base_dir: Path) -> tuple[bool, str]:
    gitignore = _read(base_dir / ".gitignore") if _exists(base_dir, ".gitignore") else ""
    ignored = {line.strip() for line in gitignore.splitlines()}
    if ".env" not in ignored:
        return False, ".gitignore 需忽略 .env"
    example = _read(base_dir / ".env.example") if _exists(base_dir, ".env.example") else ""
    if "A09_MOCK_AUTH_TOKEN" not in example or "local-demo-mock-token" not in example:
        return False, ".env.example 需给出 A09_MOCK_AUTH_TOKEN 的本地占位"
    if "A09_MOCK_HOST" not in example or "A09_MOCK_PORT" not in example:
        return False, ".env.example 需包含 A09_MOCK_HOST 与 A09_MOCK_PORT 占位"
    # 本机 .env 允许存在（README 让读者复制 .env.example 为 .env 跑 mock）；
    # 只要 .gitignore 忽略它、且它不是被跟踪文件即可；这里不做 git 调用，检查 .gitignore 即可。
    config_text = _read(base_dir / "config.py") if _exists(base_dir, "config.py") else ""
    for marker in ("A09_MOCK_AUTH_TOKEN", "ConfigError", "ALLOWED_HOSTS", "load_env_file"):
        if marker not in config_text:
            return False, f"config.py 缺少 {marker}"
    env_ts = (
        _read(base_dir / "frontend" / "src" / "env.ts")
        if _exists(base_dir, "frontend/src/env.ts")
        else ""
    )
    if "VITE_API_BASE" not in env_ts:
        return False, "frontend/src/env.ts 需读取 VITE_API_BASE"
    if re.search(r"VITE_[A-Z0-9_]*(SECRET|TOKEN|PASSWORD|KEY)", env_ts, re.IGNORECASE):
        return False, "前端 env.ts 不得读取 VITE_*SECRET/TOKEN/PASSWORD/KEY 变量"
    for relative in FRONTEND_SRC_FILES:
        if not _exists(base_dir, relative):
            continue
        src = _read(base_dir / relative)
        if re.search(r"VITE_[A-Z0-9_]*(SECRET|TOKEN|PASSWORD|KEY)", src, re.IGNORECASE):
            return False, f"{relative} 出现疑似密钥变量名"
        if SECRET_PATTERN.search(src):
            return False, f"{relative} 出现疑似真实密钥串"
    return True, ""


def check_auth_storage(base_dir: Path) -> tuple[bool, str]:
    auth_path = base_dir / "frontend" / "src" / "auth.ts"
    if not auth_path.is_file():
        return False, "缺少 frontend/src/auth.ts"
    auth_text = _read(auth_path)
    for marker in (
        "Authorization",
        "Bearer",
        "credentials",
        "same-origin",
        "include",
        "loginWithSession",
        "logout",
        "validateLoginForm",
        "SessionResponse",
        "ApiResult",
    ):
        if marker not in auth_text:
            return False, f"frontend/src/auth.ts 缺少 {marker}"
    if "会话已失效，请重新登录" not in auth_text or "请先登录" not in auth_text:
        return False, "auth.ts 需保留 401 两种提示文案"
    for relative in FRONTEND_SRC_FILES:
        if not _exists(base_dir, relative):
            continue
        src = _read(base_dir / relative)
        if LOCAL_STORAGE_PATTERN.search(src):
            return False, f"{relative} 不得使用 localStorage/sessionStorage 存令牌"
        if URL_TOKEN_PATTERN.search(src):
            return False, f"{relative} 不得把 token 放进 URL"
    for name in (
        "env.test.ts",
        "auth.test.ts",
        "upload.test.ts",
        "contract.test.ts",
        "client.test.ts",
        "components.test.tsx",
    ):
        if not _exists(base_dir, "frontend/tests/unit/" + name):
            return False, f"缺少 Vitest 单元测试 {name}"
    mock_text = _read(base_dir / "mock_server.py") if _exists(base_dir, "mock_server.py") else ""
    if (
        "Bearer" not in mock_text
        or "unauthenticated" not in mock_text
        or "invalid_token" not in mock_text
    ):
        return False, "mock_server.py 需实现 Bearer/Cookie 鉴权与 401 错误码"
    if "a05_session" not in mock_text:
        return False, "mock_server.py 需使用 A5 同形 Cookie 名 a05_session"
    for endpoint in ("/api/v1/auth/session", "/api/v1/auth/logout"):
        if endpoint not in mock_text:
            return False, f"mock_server.py 需实现教学 mock 端点 {endpoint}"
    return True, ""


def _multipart_body(
    filename: str, content_type: str, content: bytes, purpose: str | None = "item_photo"
) -> tuple[bytes, str]:
    boundary = "----a09checkBoundary"
    chunks: list[bytes] = []
    if purpose is not None:
        chunks.append(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\n'
                f"{purpose}\r\n"
            ).encode()
        )
    chunks.append(
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="{filename}"\r\nContent-Type: {content_type}\r\n\r\n'
        ).encode()
        + content
        + b"\r\n"
    )
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def check_upload(base_dir: Path) -> tuple[bool, str]:
    upload_path = base_dir / "upload.py"
    if not upload_path.is_file():
        return False, "缺少 upload.py"
    text = _read(upload_path)
    for marker in ("MAX_UPLOAD_BYTES", "ALLOWED_TYPES", "ALLOWED_FIELDS", "stored"):
        if marker not in text:
            return False, f"upload.py 缺少 {marker}"
    if '"stored": False' not in text:
        return False, "upload.py 需返回 stored: False"
    if LOCAL_WRITE_PATTERN.search(text):
        return False, "upload.py 不得写磁盘"
    for relative in ("mock_server.py", "upload.py"):
        path = base_dir / relative
        if path.is_file() and LOCAL_WRITE_PATTERN.search(_read(path)):
            return False, f"{relative} 不得写磁盘（教学 mock 不落盘）"
    # 行为检查（不是全文子串）：实际调用 handle_upload，删掉 1 MiB 条件/加 text/plain 都会失败
    try:
        upload_module = _load_module(base_dir, "upload")
        if upload_module is None:
            return False, "upload.py 不存在，无法加载"
        good_body, good_type = _multipart_body(
            "item-photo.png", "image/png", b"\x89PNG\r\n\x1a\n" + b"0" * 64
        )
        good = upload_module.handle_upload(good_body, good_type, "req-check-good")
        if good.status_code != 201 or good.payload.get("stored") is not False:
            return False, "合法 PNG 上传应返回 201 且 stored=False"
        if good.payload.get("size_bytes") != 72:
            return False, "合法 PNG 的 size_bytes 应等于字节数 72"
        if good.payload.get("filename") != "item-photo.png":
            return False, "合法 PNG 应回显清洗后的文件名"
        req_id = "req-check-upload-422"
        over_body, over_type = _multipart_body(
            "big.png", "image/png", b"\x89PNG\r\n\x1a\n" + b"0" * (1024 * 1024)
        )
        over = upload_module.handle_upload(over_body, over_type, req_id)
        if over.status_code != 422:
            return False, "超过 1 MiB 的文件应返回 422（1 MiB 上限检查可能被删）"
        if over.payload["error"].get("request_id") != req_id:
            return False, "上传 422 错误信封的 request_id 应为请求的 request_id"
        text_body, text_type = _multipart_body("notes.txt", "text/plain", b"hello")
        text_outcome = upload_module.handle_upload(text_body, text_type, "req-check-type")
        if text_outcome.status_code != 422:
            return False, "text/plain 应返回 422（类型白名单可能被放宽）"
        empty_body, empty_type = _multipart_body("empty.png", "image/png", b"")
        empty = upload_module.handle_upload(empty_body, empty_type, "req-check-empty")
        if empty.status_code != 422:
            return False, "空文件应返回 422"
    except Exception as exc:  # 行为检查异常一律 FAIL
        return False, f"上传行为检查异常：{type(exc).__name__}: {exc}"
    mock_text = _read(base_dir / "mock_server.py") if _exists(base_dir, "mock_server.py") else ""
    if "/api/v1/mock/uploads" not in mock_text:
        return False, "mock_server.py 需暴露教学端点 POST /api/v1/mock/uploads"
    cases_path = base_dir / "fixtures" / "upload_cases.json"
    if not cases_path.is_file():
        return False, "缺少 fixtures/upload_cases.json"
    cases = json.loads(_read(cases_path)).get("cases", [])
    names = {str(case.get("name")) for case in cases}
    for required in (
        "valid_png",
        "valid_webp",
        "wrong_type",
        "too_large",
        "empty_file",
        "missing_file",
    ):
        if required not in names:
            return False, f"upload_cases.json 缺少用例 {required}"
    upload_ts = (
        _read(base_dir / "frontend" / "src" / "upload.ts")
        if _exists(base_dir, "frontend/src/upload.ts")
        else ""
    )
    for marker in (
        "image/png",
        "image/jpeg",
        "image/webp",
        "1048576",
        "FormData",
        "validateUpload",
    ):
        if marker not in upload_ts:
            return False, f"frontend/src/upload.ts 缺少 {marker}"
    if "multipart/form-data" in upload_ts and "Content-Type" in upload_ts and "set(" in upload_ts:
        return False, "前端 upload.ts 不应手设 Content-Type（交给浏览器生成 boundary）"
    return True, ""


def check_frontend_tests(base_dir: Path) -> tuple[bool, str]:
    vitest_cfg = (
        _read(base_dir / "frontend" / "vitest.config.ts")
        if _exists(base_dir, "frontend/vitest.config.ts")
        else ""
    )
    for marker in ("jsdom", "tests/unit"):
        if marker not in vitest_cfg:
            return False, f"vitest.config.ts 缺少 {marker}"
    pw_cfg = (
        _read(base_dir / "frontend" / "playwright.config.ts")
        if _exists(base_dir, "frontend/playwright.config.ts")
        else ""
    )
    for marker in ("tests/e2e", "http://127.0.0.1:8770"):
        if marker not in pw_cfg:
            return False, f"playwright.config.ts 缺少 {marker}"
    spec = (
        _read(base_dir / "frontend" / "tests" / "e2e" / "fullstack.spec.ts")
        if _exists(base_dir, "frontend/tests/e2e/fullstack.spec.ts")
        else ""
    )
    if WAIT_TIMEOUT_PATTERN.search(spec):
        return False, "fullstack.spec.ts 不得使用 waitForTimeout"
    # 去掉注释和 test 标题，再检查真正的步骤代码（避免标题/注释里的关键字让删掉的步骤蒙混过关）
    spec_code = re.sub(r"//[^\n]*", "", spec)
    spec_body = re.sub(r"""test\(\s*["'][^"']*["']""", "test(", spec_code)
    for marker in ("getByRole", "getByLabel", "test(", "SP007", "SP001"):
        if marker not in spec_body:
            return False, f"fullstack.spec.ts 缺少 {marker}"
    for marker in (
        'getByLabel("合成账号")',
        'getByLabel("本地占位口令")',
        "登录",
        "加载商品",
        "商品列表",
    ):
        if marker not in spec_body:
            return False, f"fullstack.spec.ts 缺少流程步骤：{marker}"
    for marker in ('getByLabel("问题")', 'name: "提交问题"', "教学桩回复"):
        if marker not in spec_body:
            return False, f"fullstack.spec.ts 缺少提问步骤：{marker}"
    unit_texts = {}
    for name in (
        "env.test.ts",
        "auth.test.ts",
        "upload.test.ts",
        "contract.test.ts",
        "client.test.ts",
        "components.test.tsx",
    ):
        path = base_dir / "frontend" / "tests" / "unit" / name
        if not path.is_file():
            return False, f"缺少 {name}"
        unit_texts[name] = _read(path)
    if "describe(" not in unit_texts["env.test.ts"] or "expect(" not in unit_texts["env.test.ts"]:
        return False, "env.test.ts 需有 describe/expect"
    if "vi.fn" not in unit_texts["auth.test.ts"]:
        return False, "auth.test.ts 需用 vi.fn mock fetch"
    for marker in ("loginWithSession", "logout", "validateLoginForm"):
        if marker not in unit_texts["auth.test.ts"]:
            return False, f"auth.test.ts 缺少登录/登出覆盖：{marker}"
    if (
        "1 MiB" not in unit_texts["upload.test.ts"]
        and "1048576" not in unit_texts["upload.test.ts"]
    ):
        return False, "upload.test.ts 需覆盖 1 MiB 上限"
    if (
        "apiFetch" not in unit_texts["client.test.ts"]
        or "isItemOutArray" not in unit_texts["client.test.ts"]
    ):
        return False, "client.test.ts 需消费 A8 apiFetch 与类型守卫"
    if (
        "render(" not in unit_texts["components.test.tsx"]
        or "ErrorBanner" not in unit_texts["components.test.tsx"]
    ):
        return False, "components.test.tsx 需消费 A8 组件并渲染断言"
    for marker in ("ItemList", "StatusBadge", "ErrorBanner", "getByRole"):
        if marker not in unit_texts["components.test.tsx"]:
            return False, f"components.test.tsx 缺少 {marker}"
    # A8 只读副本与 A8 原文件一致（逐文件文本比对）
    a08 = base_dir.parent / "a08"
    copies = (
        ("frontend/src/a8/types/types.ts", "src/types/types.ts"),
        ("frontend/src/a8/types/api-types.ts", "src/types/api-types.ts"),
        ("frontend/src/a8/types/form-types.ts", "src/types/form-types.ts"),
        ("frontend/src/a8/types/props-types.ts", "src/types/props-types.ts"),
        ("frontend/src/a8/types/view-state.ts", "src/types/view-state.ts"),
        ("frontend/src/a8/api/endpoints.ts", "src/api/endpoints.ts"),
        ("frontend/src/a8/api/guards.ts", "src/api/guards.ts"),
        ("frontend/src/a8/api/client.ts", "src/api/client.ts"),
        ("frontend/src/a8/components/ItemList.tsx", "src/components/ItemList.tsx"),
        ("frontend/src/a8/components/StatusBadge.tsx", "src/components/StatusBadge.tsx"),
        ("frontend/src/a8/components/ErrorBanner.tsx", "src/components/ErrorBanner.tsx"),
    )
    if a08.is_dir():
        for copy_rel, original_rel in copies:
            copy_path = base_dir / copy_rel
            original_path = a08 / original_rel
            if copy_path.is_file() and original_path.is_file():
                copy_lines = [
                    line.rstrip()
                    for line in _read(copy_path).splitlines()
                    if line.strip() and not line.strip().startswith("//")
                ]
                original_lines = [
                    line.rstrip()
                    for line in _read(original_path).splitlines()
                    if line.strip() and not line.strip().startswith("//")
                ]
                if copy_lines != original_lines:
                    return False, f"A8 只读副本与 a08 不一致：{copy_rel}"
    pkg_path = base_dir / "frontend" / "package.json"
    if not pkg_path.is_file():
        return False, "缺少 frontend/package.json"
    pkg_text = _read(pkg_path)
    if '"latest"' in pkg_text:
        return False, "package.json 不得使用 latest"
    try:
        pkg = json.loads(pkg_text)
    except json.JSONDecodeError:
        return False, "package.json 不是合法 JSON"
    for name in ("scripts", "devDependencies"):
        if name not in pkg:
            return False, f"package.json 缺少 {name}"
    for dep in (
        "vitest",
        "@playwright/test",
        "typescript",
        "@testing-library/react",
        "react",
        "react-dom",
    ):
        if dep not in pkg.get("devDependencies", {}):
            return False, f"package.json devDependencies 缺少 {dep}"
    for unwanted in (
        base_dir / "frontend" / "node_modules",
        base_dir / "frontend" / "package-lock.json",
        base_dir / "frontend" / "test-results",
        base_dir / "frontend" / "playwright-report",
    ):
        if unwanted.exists():
            return False, f"不应提交 {unwanted.name}"
    return True, ""


def check_checklists_and_boundaries(base_dir: Path) -> tuple[bool, str]:
    a11y = (
        _read(base_dir / "ACCESSIBILITY_CHECKLIST.md")
        if _exists(base_dir, "ACCESSIBILITY_CHECKLIST.md")
        else ""
    )
    for marker in ("键盘", "焦点", "标签", "对比度", "axe"):
        if marker not in a11y:
            return False, f"ACCESSIBILITY_CHECKLIST.md 缺少 {marker}"
    review = (
        _read(base_dir / "CODE_REVIEW_CHECKLIST.md")
        if _exists(base_dir, "CODE_REVIEW_CHECKLIST.md")
        else ""
    )
    for marker in (
        "契约",
        "鉴权",
        "凭据",
        "CORS",
        "环境",
        "上传",
        "测试",
        "可访问性",
        "review-record",
    ):
        if marker not in review:
            return False, f"CODE_REVIEW_CHECKLIST.md 缺少 {marker}"
    for relative in ("mock_server.py", "upload.py", "cors.py", "config.py"):
        if _exists(base_dir, relative) and SECRET_PATTERN.search(_read(base_dir / relative)):
            return False, f"{relative} 出现疑似真实密钥串"
    runs = _read(base_dir / "RUNS.md") if _exists(base_dir, "RUNS.md") else ""
    if "未运行" not in runs:
        return False, "RUNS.md 需如实记录前端测试未运行"
    if "已通过" in runs and "Vitest" in runs and runs.count("未运行") == 0:
        return False, "RUNS.md 不得把未运行的测试写成已通过"
    return True, ""


def check_no_websocket(base_dir: Path) -> tuple[bool, str]:
    """独立检查：源码里不出现 WebSocket 实现（SSE vs WebSocket 只做取舍）。"""
    for relative in ("mock_server.py", "upload.py", "cors.py", "config.py", "main.py"):
        if _exists(base_dir, relative) and WEBSOCKET_PATTERN.search(_read(base_dir / relative)):
            return False, f"{relative} 不应实现 WebSocket"
    for relative in FRONTEND_SRC_FILES:
        if _exists(base_dir, relative) and WEBSOCKET_PATTERN.search(_read(base_dir / relative)):
            return False, f"{relative} 不应实现 WebSocket"
    return True, ""


def run_checks(base_dir: Path | None = None) -> list[tuple[str, bool, str]]:
    root = BASE_DIR if base_dir is None else base_dir
    checks = (
        ("文件齐全", check_files),
        ("A5 契约只读对照", check_contract),
        ("A5 错误码与 mock 端点边界", check_contract_with_a05_sources),
        ("CORS 配置与响应头", check_cors),
        ("环境变量与 .env 边界", check_env),
        ("鉴权令牌与存储口径", check_auth_storage),
        ("上传校验与不落盘", check_upload),
        ("Vitest/Playwright 源码结构", check_frontend_tests),
        ("无 WebSocket 实现", check_no_websocket),
        ("可访问性/评审清单与边界", check_checklists_and_boundaries),
    )
    results: list[tuple[str, bool, str]] = []
    for name, func in checks:
        try:
            ok, detail = func(root)
        except Exception as exc:  # 检查脚本自身异常也要显示为 FAIL，不吞掉
            ok, detail = False, f"检查异常：{type(exc).__name__}: {exc}"
        results.append((name, ok, detail))
    return results


def main_checks_text() -> str:
    return (
        "A9 check_integration：以离线文本/结构检查为主，另对 CORS 响应头与上传 handle_upload 做小段行为检查；"
        "不是 TypeScript 编译器、不是 Vitest/Playwright 测试运行器、不是 axe 扫描、不启动浏览器；"
        "前端测试是否运行见 RUNS.md。"
    )
