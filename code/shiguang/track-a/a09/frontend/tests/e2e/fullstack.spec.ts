// A9 Playwright E2E 源码（可检查源码，未运行；本章不安装 Playwright/浏览器）。
// 只写一条主流程，验证 A5 后端 + A6 同源代理页面的整链路：
// 打开 A6 页面(http://127.0.0.1:8770) → 登录 → 加载 8 件商品并看到 SP007 面议 → SP001 详情 → 提问 → 教学桩回复。
// 前置：先启动 A5（python main.py serve --port 8769）与 A6（python main.py serve --port 8770）；
// 定位优先 getByRole/getByLabel（复用 A6 的 label 与 aria-label），不用脆弱 CSS 层级，不写 waitForTimeout。
// 提问对应 A5 的 consult 端点（POST /api/v1/consultations）；A6 的 #consult-item-id 默认值是 SP001，不用再填。

import { expect, test } from "@playwright/test";

test("全栈联调主流程：登录 → 商品列表 → 详情 → 提问 → 教学桩回复", async ({ page }) => {
  await page.goto("/");

  // 1. 登录（A5 合成账号，只用于本地教学；口令见 A5 README，不是真实账号）
  await page.getByLabel("合成账号").fill("buyer_demo");
  await page.getByLabel("本地占位口令").fill("password");
  await page.getByRole("button", { name: "登录" }).click();
  await expect(page.getByRole("status").filter({ hasText: "已登录：buyer_demo" })).toBeVisible();

  // 2. 加载 8 件商品，看到 SP007 面议（price_yuan 为 null）
  await page.getByRole("button", { name: "加载商品" }).click();
  const items = page.getByRole("list", { name: "商品列表" });
  await expect(items.getByRole("listitem")).toHaveCount(8);
  await expect(items).toContainText("SP007");
  await expect(items).toContainText("价格：面议");

  // 3. 按商品编号查详情：SP001 机械键盘
  await page.getByLabel("按商品编号查询").fill("SP001");
  await page.getByRole("button", { name: "查询" }).click();
  await expect(page.getByText("SP001 ｜ 机械键盘 87键 箱说齐全")).toBeVisible();

  // 4. 提问：提交后看到教学桩回复，页面标注不是模型输出（商品编号保持默认 SP001）
  await page.getByLabel("问题").fill("成色怎么样？");
  await page.getByRole("button", { name: "提交问题" }).click();
  await expect(page.getByRole("status").filter({ hasText: "已收到教学桩回复（不是模型输出）" })).toBeVisible();
  await expect(page.getByText("机械键盘 87键 箱说齐全：成色九成新")).toBeVisible();

  // 5. 转人工与 SSE 的边界（A5 serve 无 worker，只收 queued 后 [DONE]）不在这条 E2E 里重复；未登录/越权提示见 A6。
});
