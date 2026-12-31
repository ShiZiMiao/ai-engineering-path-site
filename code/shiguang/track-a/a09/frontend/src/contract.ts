// A9 契约常量（教学源码，未运行）：
// - 端点与错误码只读对照 fixtures/api-contract.json 中登记的 A5 契约；
// - mock 上传端点是教学 mock（POST /api/v1/mock/uploads），不在 A5 契约里；
// - 参数化路径一律 encodeURIComponent，不拼未编码的用户输入。

export const A5_ENDPOINTS = {
  healthz: "/healthz",
  token: "/api/v1/auth/token",
  session: "/api/v1/auth/session",
  logout: "/api/v1/auth/logout",
  me: "/api/v1/me",
  items: "/api/v1/items",
  item: (itemId: string): string => `/api/v1/items/${encodeURIComponent(itemId)}`,
  consultations: "/api/v1/consultations",
  escalations: "/api/v1/escalations",
  job: (jobId: string): string => `/api/v1/jobs/${encodeURIComponent(jobId)}`,
  jobEvents: (jobId: string): string => `/api/v1/jobs/${encodeURIComponent(jobId)}/events`,
  labError: "/api/v1/lab/error",
} as const;

export const MOCK_ENDPOINTS = {
  uploads: "/api/v1/mock/uploads",
} as const;

export const A5_ERROR_CODES = [
  "validation_error",
  "bad_request",
  "unauthenticated",
  "invalid_token",
  "invalid_credentials",
  "forbidden",
  "not_found",
  "method_not_allowed",
  "idempotency_conflict",
  "rate_limited",
  "internal_error",
] as const;

export const A5_MODELS = [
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
] as const;
