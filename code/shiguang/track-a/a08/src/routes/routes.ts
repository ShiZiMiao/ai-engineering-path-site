// A8 最小客户端路由表与纯函数匹配：URL 即状态，覆盖本章 5 条路径与 404。
// 不做嵌套路由、loader 与错误边界；React Router 只给地图与官方入口，不安装。

export type RouteName = "items" | "itemDetail" | "consult" | "job" | "notFound";

export interface RouteMatch {
  name: RouteName;
  params: Record<string, string>;
}

export interface RouteEntry {
  name: RouteName;
  pattern: string;
  segments: string[];
}

export const ROUTES: readonly RouteEntry[] = [
  { name: "items", pattern: "/items", segments: ["items"] },
  { name: "itemDetail", pattern: "/items/:itemId", segments: ["items", ":itemId"] },
  { name: "consult", pattern: "/consult", segments: ["consult"] },
  { name: "job", pattern: "/jobs/:jobId", segments: ["jobs", ":jobId"] },
];

function splitPath(pathname: string): string[] {
  return pathname.split("/").filter((segment) => segment.length > 0);
}

export function matchRoute(pathname: string): RouteMatch {
  const parts = splitPath(pathname);
  for (const route of ROUTES) {
    if (route.segments.length !== parts.length) {
      continue;
    }
    const params: Record<string, string> = {};
    let matched = true;
    for (let index = 0; index < route.segments.length; index += 1) {
      const pattern = route.segments[index];
      const value = parts[index];
      if (pattern === undefined || value === undefined) {
        matched = false;
        break;
      }
      if (pattern.startsWith(":")) {
        params[pattern.slice(1)] = decodeURIComponent(value);
        continue;
      }
      if (pattern !== value) {
        matched = false;
        break;
      }
    }
    if (matched) {
      return { name: route.name, params };
    }
  }
  return { name: "notFound", params: {} };
}

export function routePath(name: RouteName, params: Record<string, string> = {}): string {
  switch (name) {
    case "items":
      return "/items";
    case "itemDetail":
      return `/items/${encodeURIComponent(params.itemId ?? "")}`;
    case "consult":
      return "/consult";
    case "job":
      return `/jobs/${encodeURIComponent(params.jobId ?? "")}`;
    case "notFound":
      return "/not-found";
  }
}
