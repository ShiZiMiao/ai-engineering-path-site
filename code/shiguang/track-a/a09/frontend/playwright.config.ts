// A9 Playwright 配置（可检查源码，未运行）：一条 E2E 打 A6 同源代理页面。
// 前置：先启动 A5（python main.py serve --port 8769）与 A6（python main.py serve --port 8770）；
// 本章不安装浏览器、未运行；详见 README 与 RUNS.md。
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests/e2e",
  timeout: 30_000,
  use: {
    baseURL: "http://127.0.0.1:8770",
    trace: "retain-on-failure",
  },
});
