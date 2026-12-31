// A8 视图状态：一次请求只处于一个状态，替代多个布尔字段。
// 与 A7 的 ApiResult<T>（请求结果）区分：ApiResult 是 apiFetch 的返回状态，ViewState 是页面渲染用的状态。
// A9 组件测试只读引用这份副本，不改 A8。

import type { ApiError } from "./api-types";

export type ViewState<T> =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "success"; data: T }
  | { status: "empty" }
  | { status: "error"; error: ApiError }
  | { status: "cancelled" };

// 穷尽检查示例：漏掉任一状态分支时，检查器会在 assertNever 处报错（与 A7 types.ts 的用法一致）
export function assertNeverView(value: never): never {
  throw new Error("unexpected view state: " + String(value));
}

export function describeView(state: ViewState<unknown>): string {
  switch (state.status) {
    case "idle":
      return "尚未加载";
    case "loading":
      return "加载中";
    case "success":
      return "成功";
    case "empty":
      return "暂无商品";
    case "error":
      return "错误：" + state.error.code;
    case "cancelled":
      return "已取消本次请求";
    default:
      return assertNeverView(state);
  }
}
