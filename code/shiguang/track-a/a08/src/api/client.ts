// A8 类型化 API 客户端：统一返回 ApiResult<T>，把错误信封转成 ApiError（含 429 的 retry_after）。
// 语义沿 A6 的 apiFetch：成功 / HTTP 错误 / 已取消 / 网络错误 四种分支；不把 token 放进 URL 或本地存储。

import type { ApiError, ApiResult, ValidationDetail } from "../types/api-types";
import { isAllowedPath } from "./endpoints";
import { isRecord, type Guard } from "./guards";

export interface ApiRequestOptions {
  method?: "GET" | "POST";
  body?: unknown;
  signal?: AbortSignal;
}

type UnauthorizedHandler = (hadSession: boolean) => void;

let unauthorizedHandler: UnauthorizedHandler | null = null;
let sessionPresent = false;

export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  unauthorizedHandler = handler;
}

export function setSessionPresent(present: boolean): void {
  sessionPresent = present;
}

export function unauthorizedMessage(hadSession: boolean): string {
  return hadSession ? "会话已失效，请重新登录" : "请先登录";
}

function isValidationDetail(value: unknown): value is ValidationDetail {
  return (
    isRecord(value) &&
    typeof value.loc === "string" &&
    typeof value.msg === "string" &&
    typeof value.type === "string"
  );
}

function isApiError(value: unknown): value is ApiError {
  if (!isRecord(value)) {
    return false;
  }
  const detailsOk =
    value.details === undefined ||
    (Array.isArray(value.details) && value.details.every((entry) => isValidationDetail(entry)));
  return (
    typeof value.code === "string" &&
    typeof value.message === "string" &&
    typeof value.request_id === "string" &&
    detailsOk &&
    (value.retry_after === undefined || typeof value.retry_after === "string")
  );
}

function withRetryAfter(error: ApiError, headers: Headers): ApiError {
  const retryAfter = headers.get("Retry-After");
  if (retryAfter === null) {
    return error;
  }
  return { ...error, retry_after: retryAfter };
}

function parseErrorEnvelope(text: string, status: number, headers: Headers): ApiError {
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch (err) {
      parsed = null;
    }
  }
  if (isRecord(parsed) && "error" in parsed && isApiError(parsed.error)) {
    return withRetryAfter(parsed.error, headers);
  }
  const fallback: ApiError = {
    code: "http_" + status,
    message: "请求失败（响应格式异常）",
    request_id: headers.get("X-Request-ID") ?? "",
  };
  return withRetryAfter(fallback, headers);
}

function isAbortError(err: unknown): boolean {
  return err instanceof Error && err.name === "AbortError";
}

export async function apiFetch<T>(
  path: string,
  guard: Guard<T>,
  options: ApiRequestOptions = {},
): Promise<ApiResult<T>> {
  if (!isAllowedPath(path)) {
    return {
      ok: false,
      status: 0,
      error: { code: "path_not_allowed", message: "请求路径不在 A5 白名单内", request_id: "" },
    };
  }
  const method = options.method ?? "GET";
  const headers: Record<string, string> = {};
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const init: RequestInit = { method, headers, credentials: "same-origin" };
  if (options.signal !== undefined) {
    init.signal = options.signal;
  }
  if (options.body !== undefined) {
    init.body = JSON.stringify(options.body);
  }
  try {
    const response = await fetch(path, init);
    const text = await response.text();
    if (response.ok) {
      let data: unknown = null;
      if (text) {
        try {
          data = JSON.parse(text);
        } catch (err) {
          data = null;
        }
      }
      if (text && data === null) {
        return {
          ok: false,
          status: response.status,
          error: {
            code: "invalid_json",
            message: "响应格式异常（不是合法 JSON）",
            request_id: response.headers.get("X-Request-ID") ?? "",
          },
        };
      }
      if (!guard(data)) {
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
    }
    const error = parseErrorEnvelope(text, response.status, response.headers);
    if (response.status === 401 && !path.startsWith("/api/v1/auth/") && path !== "/api/v1/me") {
      if (unauthorizedHandler !== null) {
        unauthorizedHandler(sessionPresent);
      }
    }
    return { ok: false, status: response.status, error };
  } catch (err) {
    if (isAbortError(err)) {
      return { ok: false, cancelled: true };
    }
    return {
      ok: false,
      networkError: true,
      error: {
        code: "network_error",
        message: "无法连接服务，请检查 A5 是否已在 127.0.0.1:8769 启动",
        request_id: "",
      },
    };
  }
}
