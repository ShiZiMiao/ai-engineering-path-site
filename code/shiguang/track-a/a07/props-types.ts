// 组件 props 的形状类型练习（纯类型：不写 React 组件、不写 hooks、不导入 React）。
// 这些 interface 是 A8 组件 props 的形状草稿，A8 再讲组件、props/state 与渲染。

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
