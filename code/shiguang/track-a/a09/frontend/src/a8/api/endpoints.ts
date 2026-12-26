// A5 已有接口路径常量与白名单（只读复用 A8 的副本，不新增接口、不发明路径）。
// 所有请求路径都必须经过 isAllowedPath 校验；参数一律 encodeURIComponent。

export const A5_ENDPOINTS = {
  items: "/api/v1/items",
  item: (itemId: string): string => `/api/v1/items/${encodeURIComponent(itemId)}`,
  consultations: "/api/v1/consultations",
  escalations: "/api/v1/escalations",
  job: (jobId: string): string => `/api/v1/jobs/${encodeURIComponent(jobId)}`,
  jobEvents: (jobId: string): string => `/api/v1/jobs/${encodeURIComponent(jobId)}/events`,
  me: "/api/v1/me",
  session: "/api/v1/auth/session",
  logout: "/api/v1/auth/logout",
  openapi: "/openapi.json",
} as const;

const ALLOWED_EXACT: ReadonlySet<string> = new Set([
  A5_ENDPOINTS.items,
  A5_ENDPOINTS.consultations,
  A5_ENDPOINTS.escalations,
  A5_ENDPOINTS.me,
  A5_ENDPOINTS.session,
  A5_ENDPOINTS.logout,
  A5_ENDPOINTS.openapi,
]);

const ALLOWED_PREFIXES: readonly string[] = ["/api/v1/items/", "/api/v1/jobs/"];

export function isAllowedPath(path: string): boolean {
  if (path.includes("?") || path.includes("#")) {
    return false;
  }
  if (ALLOWED_EXACT.has(path)) {
    return true;
  }
  return ALLOWED_PREFIXES.some(
    (prefix) => path.startsWith(prefix) && path.length > prefix.length,
  );
}
