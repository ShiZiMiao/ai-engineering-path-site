// A8 任务页：展示任务事件流 + 状态标签；收到 [DONE] 或终态由 useJobEvents 关闭 EventSource。
// jobId 格式与 A5 一致为 job-[0-9a-f]{12}（构造示例）；连接状态不暴露 HTTP 401（EventSource 能力边界）。

import { StatusBadge } from "../components/StatusBadge";
import { useJobEvents } from "../hooks/useJobEvents";

export interface JobPageProps {
  jobId: string;
}

export function JobPage({ jobId }: JobPageProps) {
  const { events, connection } = useJobEvents(jobId, true);
  const latest = events.length > 0 ? events[events.length - 1] : undefined;
  return (
    <section aria-labelledby="job-heading">
      <h2 id="job-heading">任务进度</h2>
      <p role="status" aria-live="polite">
        {connection === "connecting"
          ? "连接中…"
          : connection === "open"
            ? "已连接"
            : connection === "done"
              ? "已结束"
              : connection === "error"
                ? "连接中断；请检查登录状态或网络"
                : "尚未连接"}
      </p>
      {latest ? (
        <StatusBadge status={latest.status} />
      ) : (
        <p>尚未收到事件</p>
      )}
      <ul aria-label="任务事件流">
        {events.map((chunk) => (
          <li key={chunk.seq}>
            seq {chunk.seq} · {chunk.status} · attempts {chunk.attempts}
            {chunk.wait_ms !== undefined ? ` · 等待 ${chunk.wait_ms} ms` : ""}
            {chunk.error_code !== undefined ? ` · ${chunk.error_code}` : ""}
            {chunk.request_id !== null ? ` · request_id ${chunk.request_id}` : ""}
          </li>
        ))}
      </ul>
    </section>
  );
}
