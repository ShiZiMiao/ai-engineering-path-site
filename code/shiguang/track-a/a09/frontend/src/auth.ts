// A9 鉴权令牌与凭据模式（教学源码，未运行）：
// - Bearer token 只存模块级内存变量（刷新丢失，防 XSS 持久化窃取）；不写浏览器本地存储；
// - 不把 token 放进 URL/查询串；Session Cookie 由浏览器同源自动携带；
// - credentialsMode：同源用 "same-origin"，跨源直连用 "include"（需服务端 Allow-Credentials 且 Allow-Origin 不能是 *）；
// - 401 两种提示沿用 A6/A8 口径：未登录“请先登录”，已登录会话/令牌失效“会话已失效，请重新登录”；
// - loginWithSession / logout 消费 A7 的表单类型（LoginForm、validateLoginForm）与 A5 接口类型
//   （SessionResponse、LogoutResponse、ApiResult<T>、ApiError），把“完整登录/登出与令牌管理归 A9”落到代码。

import type { ApiError, ApiResult, LogoutResponse, SessionResponse } from "./a8/types/api-types";
import { validateLoginForm, type LoginForm } from "./a8/types/form-types";
import { A5_ENDPOINTS } from "./a8/api/endpoints";
import { isRecord } from "./a8/api/guards";

let accessToken: string | null = null;

export function setAccessToken(token: string): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function clearAccessToken(): void {
  accessToken = null;
}

export function authHeaders(token: string | null = accessToken): Record<string, string> {
  if (!token) {
    return {};
  }
  return { Authorization: "Bearer " + token };
}

export function credentialsMode(crossOrigin: boolean): RequestCredentials {
  return crossOrigin ? "include" : "same-origin";
}

export function unauthorizedMessage(hadSession: boolean): string {
  return hadSession ? "会话已失效，请重新登录" : "请先登录";
}

export interface UnauthorizedAction {
  clearToken: boolean;
  message: string;
  redirectToLogin: boolean;
}

export function onUnauthorized(hadSession: boolean): UnauthorizedAction {
  clearAccessToken();
  return {
    clearToken: true,
    message: unauthorizedMessage(hadSession),
    redirectToLogin: true,
  };
}

function isSessionResponse(value: unknown): value is SessionResponse {
  return (
    isRecord(value) &&
    typeof value.username === "string" &&
    typeof value.role === "string" &&
    typeof value.tenant_id === "string" &&
    typeof value.expires_in === "number"
  );
}

function isLogoutResponse(value: unknown): value is LogoutResponse {
  return isRecord(value) && typeof value.ok === "boolean";
}

async function parseFailure(response: Response): Promise<ApiError> {
  let text = "";
  try {
    text = await response.text();
  } catch (err) {
    text = "";
  }
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch (err) {
      parsed = null;
    }
  }
  if (isRecord(parsed) && isRecord(parsed.error) && typeof parsed.error.code === "string") {
    const raw = parsed.error;
    const code = raw.code;
    const message = typeof raw.message === "string" ? raw.message : "请求失败";
    const requestId = typeof raw.request_id === "string" ? raw.request_id : "";
    const retryAfter = response.headers.get("Retry-After");
    const error: ApiError = { code, message, request_id: requestId };
    return retryAfter === null ? error : { ...error, retry_after: retryAfter };
  }
  return {
    code: "http_" + response.status,
    message: "请求失败（响应格式异常）",
    request_id: response.headers.get("X-Request-ID") ?? "",
  };
}

// 登录：先跑 A7 的 validateLoginForm 提前提示，再 POST /api/v1/auth/session。
// 成功后 Session Cookie 由浏览器保存（HttpOnly，脚本读不到）；不把 token 写进本地存储。
export async function loginWithSession(
  form: LoginForm,
  crossOrigin = false,
): Promise<ApiResult<SessionResponse>> {
  const errors = validateLoginForm(form);
  if (errors.length > 0) {
    return {
      ok: false,
      status: 0,
      error: { code: "invalid_form", message: errors.join("；"), request_id: "" },
    };
  }
  try {
    const response = await fetch(A5_ENDPOINTS.session, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: credentialsMode(crossOrigin),
      body: JSON.stringify(form),
    });
    if (!response.ok) {
      return { ok: false, status: response.status, error: await parseFailure(response) };
    }
    let data: unknown = null;
    try {
      data = await response.json();
    } catch (err) {
      data = null;
    }
    if (!isSessionResponse(data)) {
      return {
        ok: false,
        status: response.status,
        error: {
          code: "invalid_shape",
          message: "响应形状与预期类型不符",
          request_id: response.headers.get("X-Request-ID") ?? "",
        },
      };
    }
    clearAccessToken();
    return { ok: true, status: response.status, data };
  } catch (err) {
    return {
      ok: false,
      networkError: true,
      error: { code: "network_error", message: "无法连接服务", request_id: "" },
    };
  }
}

// 登出：先清内存里的 Bearer token，再调用 POST /api/v1/auth/logout 让服务端删除 Session。
// 无论服务端返回什么，本地令牌都已清掉；失败只把错误返回给调用方提示。
export async function logout(crossOrigin = false): Promise<ApiResult<LogoutResponse>> {
  const headers = authHeaders();
  clearAccessToken();
  try {
    const response = await fetch(A5_ENDPOINTS.logout, {
      method: "POST",
      headers,
      credentials: credentialsMode(crossOrigin),
    });
    if (!response.ok) {
      return { ok: false, status: response.status, error: await parseFailure(response) };
    }
    let data: unknown = null;
    try {
      data = await response.json();
    } catch (err) {
      data = null;
    }
    if (!isLogoutResponse(data)) {
      return {
        ok: false,
        status: response.status,
        error: {
          code: "invalid_shape",
          message: "响应形状与预期类型不符",
          request_id: response.headers.get("X-Request-ID") ?? "",
        },
      };
    }
    return { ok: true, status: response.status, data };
  } catch (err) {
    return {
      ok: false,
      networkError: true,
      error: { code: "network_error", message: "无法连接服务", request_id: "" },
    };
  }
}
