// A8 fixture 转换函数（离线阅读/离线检查用，不联网、不调用真实服务）：
// 接收调用方已读入的 fixtures/*.json 解析结果（raw 对象）或 fixtures/job-events.jsonl 原始文本，
// 校验并转换成与 A5 接口同形的 ApiResult<T> 或 SseFrame 序列。
// 本文件不读文件、不发请求，也没有 loading/cancelled/reload 状态机（那些在 useApi）；
// fixtures 是构造示例，不是数据集、不是真实响应，不改案例圣经；真实联调（A6 同源代理 / CORS）归 A9。

import type {
  ApiError,
  ApiResult,
  ConsultationResponse,
  ItemOut,
  SseFrame,
} from "../types/api-types";
import { isConsultationResponse, isItemOutArray, parseSseFrame } from "./guards";

interface FixtureSuccess {
  status?: unknown;
  data?: unknown;
}

interface FixtureFailure {
  status?: unknown;
  headers?: unknown;
  body?: unknown;
}

export function loadItemsFromFixture(raw: unknown): ApiResult<ItemOut[]> {
  if (typeof raw !== "object" || raw === null) {
    return fixtureShapeError();
  }
  const payload = raw as FixtureSuccess;
  const data = payload.data;
  if (typeof payload.status !== "number" || !isItemOutArray(data)) {
    return fixtureShapeError();
  }
  return { ok: true, status: payload.status, data };
}

export function loadConsultationFromFixture(raw: unknown): ApiResult<ConsultationResponse> {
  if (typeof raw !== "object" || raw === null) {
    return fixtureShapeError();
  }
  const payload = raw as FixtureSuccess;
  if (typeof payload.status !== "number" || !isConsultationResponse(payload.data)) {
    return fixtureShapeError();
  }
  return { ok: true, status: payload.status, data: payload.data };
}

export function loadErrorFromFixture(raw: unknown): ApiResult<never> {
  if (typeof raw !== "object" || raw === null) {
    return fixtureShapeError();
  }
  const payload = raw as FixtureFailure;
  if (
    typeof payload.status !== "number" ||
    typeof payload.body !== "object" ||
    payload.body === null
  ) {
    return fixtureShapeError();
  }
  const body = payload.body as { error?: unknown };
  if (!isFixtureError(body.error)) {
    return fixtureShapeError();
  }
  const error: ApiError = { ...body.error };
  if (typeof payload.headers === "object" && payload.headers !== null) {
    const headers = payload.headers as Record<string, unknown>;
    const retryAfter = headers["Retry-After"];
    if (typeof retryAfter === "string") {
      error.retry_after = retryAfter;
    }
  }
  return { ok: false, status: payload.status, error };
}

// 解析调用方读入的 fixtures/job-events.jsonl 原始文本（每行一条 `data: ...` 的 SSE 事件帧）为 SseFrame 序列。
// 与 useJobEvents 的 onmessage 共用 parseSseFrame，
// 离线对照 queued → running → retrying(wait_ms) → succeeded → [DONE]。
export function loadJobEventsFromFixture(raw: string): SseFrame[] {
  const frames: SseFrame[] = [];
  for (const line of raw.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (trimmed.length === 0 || !trimmed.startsWith("data:")) {
      continue;
    }
    const frame = parseSseFrame(trimmed.slice("data:".length).trim());
    if (frame !== null) {
      frames.push(frame);
    }
  }
  return frames;
}

function isFixtureError(value: unknown): value is Omit<ApiError, "retry_after"> {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const candidate = value as Record<string, unknown>;
  return (
    typeof candidate.code === "string" &&
    typeof candidate.message === "string" &&
    typeof candidate.request_id === "string"
  );
}

function fixtureShapeError(): ApiResult<never> {
  return {
    ok: false,
    status: 0,
    error: { code: "fixture_invalid", message: "fixture 形状不符合预期", request_id: "" },
  };
}
