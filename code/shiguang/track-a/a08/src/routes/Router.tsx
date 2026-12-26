// A8 极简客户端路由器：只覆盖本章 5 条路径与 404；读 pathname、监听 popstate、拦截链接、navigate。
// 不做嵌套路由、loader 与错误边界；URL 不放 token 或敏感信息。

import type { MouseEvent, ReactNode } from "react";
import { useEffect, useState } from "react";

import type { RouteMatch } from "./routes";
import { matchRoute } from "./routes";

export interface RouterProps {
  render: (match: RouteMatch) => ReactNode;
}

function currentPathname(): string {
  return window.location.pathname;
}

export function navigate(path: string): void {
  if (path.length === 0 || path.startsWith("//")) {
    return;
  }
  window.history.pushState({}, "", path);
  window.dispatchEvent(new PopStateEvent("popstate"));
}

export function Router({ render }: RouterProps) {
  const [pathname, setPathname] = useState<string>(currentPathname());

  useEffect(() => {
    const onPopState = (): void => {
      setPathname(currentPathname());
    };
    window.addEventListener("popstate", onPopState);
    return () => {
      window.removeEventListener("popstate", onPopState);
    };
  }, []);

  return <>{render(matchRoute(pathname))}</>;
}

export interface NavLinkProps {
  to: string;
  children: ReactNode;
}

export function NavLink({ to, children }: NavLinkProps) {
  const onClick = (event: MouseEvent<HTMLAnchorElement>): void => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    event.preventDefault();
    navigate(to);
  };
  return (
    <a href={to} onClick={onClick}>
      {children}
    </a>
  );
}
