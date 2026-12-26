// A8 入口挂载（示意源码，不实跑）：本地预览/构建由读者自愿安装工具链后进行，见 README。
// 真实完整联调（同源代理、CORS、令牌、上传）归 A9。

import { createRoot } from "react-dom/client";

import { App } from "./App";

const container = document.getElementById("root");
if (container !== null) {
  createRoot(container).render(<App />);
}
