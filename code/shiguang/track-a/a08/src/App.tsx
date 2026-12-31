// A8 根组件：会话提示 + 路由表分发（5 条路径与 404）。
// 401 统一处理：在挂载时把 setUnauthorizedHandler 接进来，业务接口 401 由 client.ts 回调更新会话提示，
// 未登录显示“请先登录”，已登录会话过期显示“会话已失效，请重新登录”（与 A6 口径一致）。
// hasSession 是本地演示状态，页头“切换演示会话”按钮同时更新 hasSession 与提示文字（已登录（演示）/未登录），
// 方便读者两种 401 提示都能触发；401 回调会覆盖为“请先登录”或“会话已失效，请重新登录”；
// 真实登录/登出与完整联调归 A9，本章只用本地 state 演示接线。

import { useEffect, useState } from "react";

import { setSessionPresent, setUnauthorizedHandler, unauthorizedMessage } from "./api/client";
import { StatusBadge } from "./components/StatusBadge";
import { JobPage } from "./pages/JobPage";
import { ConsultPage } from "./pages/ConsultPage";
import { ItemDetailPage } from "./pages/ItemDetailPage";
import { ItemsPage } from "./pages/ItemsPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { Router } from "./routes/Router";
import { matchRoute } from "./routes/routes";

export function App() {
  const [sessionNote, setSessionNote] = useState<string>("未登录");
  const [hasSession, setHasSession] = useState<boolean>(false);

  useEffect(() => {
    setSessionPresent(hasSession);
    setUnauthorizedHandler((hadSession) => {
      setSessionNote(unauthorizedMessage(hadSession));
    });
    return () => {
      setUnauthorizedHandler(null);
    };
  }, [hasSession]);

  const toggleSession = (): void => {
    const next = !hasSession;
    setHasSession(next);
    setSessionNote(next ? "已登录（演示）" : "未登录");
  };

  return (
    <main>
      <header>
        <h1>拾光集市 · 前端页面（React 教学页）</h1>
        <p role="status" aria-live="polite">
          {sessionNote}
        </p>
        <button type="button" onClick={toggleSession}>
          切换演示会话（当前：{hasSession ? "已登录" : "未登录"}）
        </button>
        <StatusBadge status="queued" label="示例状态" />
      </header>
      <Router
        render={(match) => {
          switch (match.name) {
            case "items":
              return <ItemsPage />;
            case "itemDetail":
              return <ItemDetailPage itemId={match.params.itemId ?? ""} />;
            case "consult":
              return <ConsultPage />;
            case "job":
              return <JobPage jobId={match.params.jobId ?? ""} />;
            case "notFound":
              return <NotFoundPage />;
            default:
              return <NotFoundPage />;
          }
        }}
      />
    </main>
  );
}

export function resolvePage(pathname: string): string {
  return matchRoute(pathname).name;
}
