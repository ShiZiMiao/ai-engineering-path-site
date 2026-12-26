// 组件 props 形状（A8 自 A7 props-types.ts 只读复制；保留 A7 三个接口原字段，只新增可选字段）。
// 与 A7 的差异（文件头列差异）：
//   - ErrorBannerProps 新增可选字段 onRetry?: () => void（可选，不改原字段 error）。
// A8 用它写真实组件；A7 原文件不修改。

import type { ApiError, ItemOut } from "./api-types";
import type { JobStatus } from "./types";

export interface ItemListProps {
  items: ItemOut[];
  loading: boolean;
  onSelect?: (itemId: string) => void;
}

export interface StatusBadgeProps {
  status: JobStatus;
  label?: string;
}

export interface ErrorBannerProps {
  error: ApiError;
  onRetry?: () => void;
}

// 调用方检查可选回调的最小样例（普通函数，不是组件；Python 离线检查不执行这段逻辑）
export function selectFirstItem(props: ItemListProps): string | undefined {
  const first = props.items[0];
  if (first === undefined) {
    return undefined;
  }
  if (props.onSelect) {
    props.onSelect(first.item_id);
  }
  return first.item_id;
}
