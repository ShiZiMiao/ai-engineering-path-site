// 对照参考（Vue 3 Composition API composable），不运行、不构建、不验收。
// 与 A8 React 的 src/hooks/useApi.ts 对照：
//   useState ↔ ref/reactive；派生 ↔ computed；useEffect + cleanup ↔ watch/watchEffect + onUnmounted；
//   AbortController 清理语义相同；React 的 useRef 是“跨渲染可变盒子”，Vue 的 ref 是响应式，同名不同义。

import { computed, onUnmounted, ref, watch } from "vue";

import type { ItemOut } from "../src/types/api-types";
import { isItemOut } from "../src/types/api-types";

export type ViewStatus = "idle" | "loading" | "success" | "empty" | "error" | "cancelled";

export function useItems() {
  const status = ref<ViewStatus>("idle");
  const items = ref<ItemOut[]>([]);
  const errorMessage = ref<string>("");
  let controller: AbortController | null = null;
  const attempt = ref(0);

  async function load(): Promise<void> {
    controller?.abort();
    controller = new AbortController();
    status.value = "loading";
    try {
      const response = await fetch("/api/v1/items", {
        credentials: "same-origin",
        signal: controller.signal,
      });
      if (!response.ok) {
        status.value = "error";
        errorMessage.value = `HTTP ${response.status}`;
        return;
      }
      const raw: unknown = await response.json();
      if (!Array.isArray(raw) || !raw.every((entry) => isItemOut(entry))) {
        status.value = "error";
        errorMessage.value = "响应形状与预期类型不符";
        return;
      }
      items.value = raw;
      status.value = raw.length === 0 ? "empty" : "success";
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") {
        status.value = "cancelled";
        return;
      }
      status.value = "error";
      errorMessage.value = "网络错误";
    }
  }

  watch(attempt, () => {
    void load();
  });

  onUnmounted(() => {
    controller?.abort();
  });

  const inPersonCount = computed(
    () => items.value.filter((item) => item.price_yuan === null).length,
  );

  function reload(): void {
    attempt.value += 1;
  }

  return { status, items, errorMessage, inPersonCount, reload };
}
