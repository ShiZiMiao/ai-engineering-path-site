// A8 状态视图：按 ViewState<T> 的判别字段 status 渲染加载/空/错误/已取消/成功；success 时交给 renderData。
// 状态用 switch 穷尽检查，漏分支会在 assertNeverView 处报错（与 A7 的 assertNever 同原理）。

import type { ReactNode } from "react";

import { assertNeverView } from "../types/view-state";
import type { ViewState } from "../types/view-state";
import { ErrorBanner } from "./ErrorBanner";

export interface StateViewProps<T> {
  state: ViewState<T>;
  onRetry?: () => void;
  renderData: (data: T) => ReactNode;
}

export function StateView<T>({ state, onRetry, renderData }: StateViewProps<T>) {
  switch (state.status) {
    case "idle":
      return <p role="status">尚未加载</p>;
    case "loading":
      return (
        <p role="status" aria-busy="true">
          加载中…
        </p>
      );
    case "empty":
      return <p role="status">暂无商品</p>;
    case "cancelled":
      return <p role="status">已取消本次请求</p>;
    case "error":
      return <ErrorBanner error={state.error} onRetry={onRetry} />;
    case "success":
      return <>{renderData(state.data)}</>;
    default:
      return assertNeverView(state);
  }
}
