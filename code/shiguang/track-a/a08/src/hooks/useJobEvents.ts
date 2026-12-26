// A8 任务事件流 hook：用 EventSource 订阅 A5 的 SSE，收到 [DONE] 或终态后 close()。
// 同源 EventSource 自动带 Cookie；不把 token 放进 URL；onerror 只提示中断/未登录（EventSource 不暴露 401）。

import { useEffect, useRef, useState } from "react";

import { A5_ENDPOINTS } from "../api/endpoints";
import { parseSseFrame } from "../api/guards";
import type { SseChunk } from "../types/api-types";

export type SseConnectionStatus = "idle" | "connecting" | "open" | "done" | "error";

export interface UseJobEventsResult {
  events: SseChunk[];
  connection: SseConnectionStatus;
}

const TERMINAL_STATUSES: ReadonlySet<string> = new Set(["succeeded", "failed"]);

export function useJobEvents(jobId: string, enabled: boolean): UseJobEventsResult {
  const [events, setEvents] = useState<SseChunk[]>([]);
  const [connection, setConnection] = useState<SseConnectionStatus>("idle");
  const seenSeqRef = useRef<Set<number>>(new Set());

  useEffect(() => {
    if (!enabled || jobId.length === 0) {
      return;
    }
    seenSeqRef.current = new Set<number>();
    setEvents([]);
    setConnection("connecting");
    const source = new EventSource(A5_ENDPOINTS.jobEvents(jobId));
    source.onopen = () => {
      setConnection("open");
    };
    source.onmessage = (event: MessageEvent<string>) => {
      const frame = parseSseFrame(event.data);
      if (frame === null) {
        return;
      }
      if (frame === "[DONE]") {
        source.close();
        setConnection("done");
        return;
      }
      if (seenSeqRef.current.has(frame.seq)) {
        return;
      }
      seenSeqRef.current.add(frame.seq);
      setEvents((prev) => [...prev, frame]);
      if (TERMINAL_STATUSES.has(frame.status)) {
        source.close();
        setConnection("done");
      }
    };
    source.onerror = () => {
      source.close();
      setConnection("error");
    };
    return () => {
      source.close();
      setConnection("idle");
    };
  }, [jobId, enabled]);

  return { events, connection };
}
