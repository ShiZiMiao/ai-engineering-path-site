// A8 运行时类型守卫（A9 只读副本）：在 unknown 边界上确认关键字段，避免直接 as 成业务类型。
// 守卫只做“形状是否对”的最小检查，不替代 A5 Pydantic 的完整校验（长度、正则、extra="forbid"）。

import type {
  ConsultationResponse,
  ItemOut,
  JobOut,
  Principal,
  SessionResponse,
  SseChunk,
  SseFrame,
} from "../types/api-types";
import { isItemOut } from "../types/api-types";
import type { AuthMethod, JobStatus, Role } from "../types/types";

export type Guard<T> = (value: unknown) => value is T;

const JOB_STATUS_SET: ReadonlySet<string> = new Set(["queued", "running", "retrying", "succeeded", "failed"]);
const ROLE_SET: ReadonlySet<string> = new Set(["viewer", "support", "admin"]);
const AUTH_METHOD_SET: ReadonlySet<string> = new Set(["jwt", "session"]);

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isJobStatus(value: unknown): value is JobStatus {
  return typeof value === "string" && JOB_STATUS_SET.has(value);
}

function isRole(value: unknown): value is Role {
  return typeof value === "string" && ROLE_SET.has(value);
}

function isAuthMethod(value: unknown): value is AuthMethod {
  return typeof value === "string" && AUTH_METHOD_SET.has(value);
}

export function isItemOutArray(value: unknown): value is ItemOut[] {
  return Array.isArray(value) && value.every((entry) => isItemOut(entry));
}

export function isConsultationResponse(value: unknown): value is ConsultationResponse {
  return (
    isRecord(value) &&
    typeof value.item_id === "string" &&
    typeof value.answer === "string" &&
    typeof value.stub === "boolean"
  );
}

export function isJobOut(value: unknown): value is JobOut {
  return (
    isRecord(value) &&
    typeof value.job_id === "string" &&
    isJobStatus(value.status) &&
    typeof value.attempts === "number" &&
    typeof value.item_id === "string" &&
    (value.result === null || isRecord(value.result)) &&
    (value.error_code === null || typeof value.error_code === "string") &&
    (value.webhook_status === null || typeof value.webhook_status === "string") &&
    typeof value.created_at === "number" &&
    typeof value.updated_at === "number"
  );
}

export function isPrincipal(value: unknown): value is Principal {
  return (
    isRecord(value) &&
    typeof value.username === "string" &&
    isRole(value.role) &&
    typeof value.tenant_id === "string" &&
    isAuthMethod(value.auth_method)
  );
}

export function isSessionResponse(value: unknown): value is SessionResponse {
  return (
    isRecord(value) &&
    typeof value.username === "string" &&
    isRole(value.role) &&
    typeof value.tenant_id === "string" &&
    typeof value.expires_in === "number"
  );
}

export function isSseChunk(value: unknown): value is SseChunk {
  return (
    isRecord(value) &&
    typeof value.job_id === "string" &&
    (value.request_id === null || typeof value.request_id === "string") &&
    typeof value.seq === "number" &&
    isJobStatus(value.status) &&
    typeof value.attempts === "number" &&
    (value.wait_ms === undefined || typeof value.wait_ms === "number") &&
    (value.error_code === undefined || typeof value.error_code === "string")
  );
}

export function parseSseFrame(raw: string): SseFrame | null {
  if (raw === "[DONE]") {
    return "[DONE]";
  }
  let parsed: unknown = null;
  try {
    parsed = JSON.parse(raw);
  } catch (err) {
    return null;
  }
  return isSseChunk(parsed) ? parsed : null;
}
