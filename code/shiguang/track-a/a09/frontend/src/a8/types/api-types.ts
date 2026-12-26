// A5 接口类型（手写对照 code/shiguang/track-a/a05/schemas.py 与 SSE chunk 字段）。
// 只读复用 A5 已有契约；字段名、可选/可空与 A5 实际一致；不新增接口、不改 A5。

import type { AuthMethod, JobStatus, Role } from "./types";

export type { AuthMethod, JobStatus, Role } from "./types";

export interface ValidationDetail {
  loc: string;
  msg: string;
  type: string;
}

// A5 错误信封 error 字段的响应体形状（不含客户端附加字段）
export interface ErrorDetail {
  code: string;
  message: string;
  request_id: string;
  details?: ValidationDetail[];
}

// 客户端错误对象：与 ErrorDetail 同四个字段，另加 A6 apiFetch 从响应头 Retry-After 读到的 retry_after
// （不是 A5 响应体字段，所以不放进 ErrorDetail / ErrorResponse）。展开写便于离线检查逐字段核对。
export interface ApiError {
  code: string;
  message: string;
  request_id: string;
  details?: ValidationDetail[];
  retry_after?: string;
}

export interface ItemOut {
  item_id: string;
  title: string;
  price: string;
  condition: string;
  category: string;
  price_yuan: number | null;
}

export interface ConsultationRequest {
  item_id: string;
  question: string;
}

export interface ConsultationResponse {
  item_id: string;
  answer: string;
  stub: boolean;
}

export interface TokenRequest {
  username: string;
  password: string;
}

export interface SessionRequest {
  username: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  username: string;
  role: Role;
  tenant_id: string;
}

export interface SessionResponse {
  username: string;
  role: Role;
  tenant_id: string;
  expires_in: number;
}

export interface LogoutResponse {
  ok: boolean;
}

export interface Principal {
  username: string;
  role: Role;
  tenant_id: string;
  auth_method: AuthMethod;
}

export interface EscalationRequest {
  item_id: string;
  reason: string;
  callback_url?: string | null;
}

export interface JobAccepted {
  job_id: string;
  status: JobStatus;
  location: string;
  replayed: boolean;
}

export interface JobOut {
  job_id: string;
  status: JobStatus;
  attempts: number;
  item_id: string;
  result: Record<string, unknown> | null;
  error_code: string | null;
  webhook_status: string | null;
  created_at: number;
  updated_at: number;
}

export interface ErrorResponse {
  error: ErrorDetail;
}

// SSE 事件帧：A5 jobs.py event_stream 的 chunk；[DONE] 是字符串，不是 JSON
export interface SseChunk {
  job_id: string;
  request_id: string | null;
  seq: number;
  status: JobStatus;
  attempts: number;
  wait_ms?: number;
  error_code?: string;
}

export type SseFrame = SseChunk | "[DONE]";

// A6 apiFetch 返回的四种形状：成功、HTTP 错误、已取消、网络错误。
// 收窄：先用 ok 分成功/失败；失败分支用 "cancelled" in result、"networkError" in result
// 判断（不是所有分支都有 cancelled/networkError 属性，直接 result.cancelled 会报错），
// 剩下才是 HTTP 错误分支，这时才能访问 status 与 error。
export type ApiResult<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; error: ApiError }
  | { ok: false; cancelled: true }
  | { ok: false; networkError: true; error: ApiError };

// 收窄示例：先判 ok，再用 "cancelled" in / "networkError" in 判键，最后剩下的才是 HTTP 错误分支
export function describeResult<T>(result: ApiResult<T>): string {
  if (result.ok) {
    return "成功，status=" + result.status;
  }
  if ("cancelled" in result) {
    return "已取消";
  }
  if ("networkError" in result) {
    return "网络错误：" + result.error.message;
  }
  return "HTTP 错误：" + result.status + " " + result.error.code;
}

// 最小类型守卫样例：只校验关键字段，不能替代 A5 的完整运行时校验
export function isItemOut(value: unknown): value is ItemOut {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const candidate = value as Record<string, unknown>;
  return (
    typeof candidate.item_id === "string" &&
    typeof candidate.title === "string" &&
    typeof candidate.price === "string" &&
    typeof candidate.condition === "string" &&
    typeof candidate.category === "string" &&
    (candidate.price_yuan === null || typeof candidate.price_yuan === "number")
  );
}
