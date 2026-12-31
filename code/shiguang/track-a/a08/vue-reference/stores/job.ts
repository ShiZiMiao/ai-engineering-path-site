// 对照参考（Pinia 状态管理片段），不运行、不构建、不验收。
// 与 A8 本章“组件内状态 + 自定义 hook”对照：全局状态放 store；本章不引入状态管理库，只给地图。

import { defineStore } from "pinia";
import { computed, ref } from "vue";

import type { SseChunk } from "../../src/types/api-types";

export const useJobStore = defineStore("job", () => {
  const events = ref<SseChunk[]>([]);
  const connection = ref<"idle" | "connecting" | "open" | "done" | "error">("idle");

  const latestStatus = computed(() =>
    events.value.length > 0 ? events.value[events.value.length - 1].status : "queued",
  );

  function pushEvent(chunk: SseChunk): void {
    if (events.value.some((entry) => entry.seq === chunk.seq)) {
      return;
    }
    events.value = [...events.value, chunk];
  }

  function reset(): void {
    events.value = [];
    connection.value = "idle";
  }

  return { events, connection, latestStatus, pushEvent, reset };
});
