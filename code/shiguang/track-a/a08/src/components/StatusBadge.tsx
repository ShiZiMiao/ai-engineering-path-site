// A8 任务状态标签：props 来自 A7 的 StatusBadgeProps；不传 label 时按 status 给默认文案。
// 状态联合 JobStatus 来自 A7 types.ts，穷尽检查漏分支会在 assertNever 处报错。

import { assertNever, type JobStatus } from "../types/types";
import type { StatusBadgeProps } from "../types/props-types";

export function defaultStatusLabel(status: JobStatus): string {
  switch (status) {
    case "queued":
      return "排队";
    case "running":
      return "运行中";
    case "retrying":
      return "重试中";
    case "succeeded":
      return "成功";
    case "failed":
      return "失败";
    default:
      return assertNever(status);
  }
}

export function StatusBadge({ status, label }: StatusBadgeProps) {
  const text = label ?? defaultStatusLabel(status);
  return (
    <span data-status={status} role="status">
      {text}
    </span>
  );
}
