// A8 错误横幅（A9 只读副本）：显示 A5 错误信封的 code / message / details（字段路径）/ request_id；
// 429 显示“等待 N 秒后再试”；不显示堆栈。props 来自 A8 props-types.ts（只新增可选 onRetry）。

import type { ErrorBannerProps } from "../types/props-types";

export function errorSummary(error: ErrorBannerProps["error"]): string {
  const parts: string[] = [];
  if (error.code) {
    parts.push("错误：" + error.code);
  }
  if (error.message) {
    parts.push(error.message);
  }
  if (error.details && error.details.length > 0) {
    const fields = error.details.map((detail) => `${detail.loc}：${detail.msg}`);
    parts.push("字段：" + fields.join("；"));
  }
  if (error.retry_after) {
    parts.push("等待 " + error.retry_after + " 秒后再试");
  }
  if (error.request_id) {
    parts.push("request_id：" + error.request_id);
  }
  return parts.join(" ｜ ");
}

export function ErrorBanner({ error, onRetry }: ErrorBannerProps) {
  return (
    <div role="alert">
      <p>{errorSummary(error)}</p>
      {onRetry ? (
        <button type="button" onClick={onRetry}>
          重试
        </button>
      ) : null}
    </div>
  );
}
