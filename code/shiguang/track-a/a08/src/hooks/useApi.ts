// A8 通用请求 hook：使用 ViewState<T> 状态机、reload 重试、cleanup 取消上一个请求、过期响应忽略。
// 依赖数组由调用方传入（例如 [itemId]）；此时参数变化会自动重新请求并在清理时取消旧请求。

import { useCallback, useEffect, useState } from "react";

import type { ApiResult } from "../types/api-types";
import type { ViewState } from "../types/view-state";

export interface UseApiOptions<T> {
  isEmpty?: (data: T) => boolean;
}

export interface UseApiResult<T> {
  state: ViewState<T>;
  reload: () => void;
}

export function useApi<T>(
  loader: (signal: AbortSignal) => Promise<ApiResult<T>>,
  deps: readonly unknown[],
  options: UseApiOptions<T> = {},
): UseApiResult<T> {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<ViewState<T>>({ status: "idle" });

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    setState({ status: "loading" });
    const run = async (): Promise<void> => {
      const result = await loader(controller.signal);
      if (!active) {
        return;
      }
      if (result.ok) {
        const empty = options.isEmpty ? options.isEmpty(result.data) : false;
        setState(empty ? { status: "empty" } : { status: "success", data: result.data });
        return;
      }
      if ("cancelled" in result) {
        setState({ status: "cancelled" });
        return;
      }
      setState({ status: "error", error: result.error });
    };
    void run();
    return () => {
      active = false;
      controller.abort();
    };
  }, [...deps, attempt]);

  const reload = useCallback(() => {
    setAttempt((prev) => prev + 1);
  }, []);

  return { state, reload };
}
