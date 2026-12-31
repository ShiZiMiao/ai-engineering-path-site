// A8 404 页：未匹配路径的兜底页；不访问服务端，不仿造接口数据。

import { NavLink } from "../routes/Router";

export function NotFoundPage() {
  return (
    <section aria-labelledby="not-found-heading">
      <h2 id="not-found-heading">页面不存在</h2>
      <p>未匹配到路由；请检查地址，或返回商品列表。</p>
      <NavLink to="/items">返回商品列表</NavLink>
    </section>
  );
}
