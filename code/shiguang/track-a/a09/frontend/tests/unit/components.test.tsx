// A9 前端组件测试源码（可检查源码，未运行）：
// 消费 A8 的组件（只读副本 src/a8/components/）与 A7 的 props 类型（src/a8/types/props-types.ts），
// 按角色/文本查询，只断言用户看得到的内容，不断言样式与内部 state。
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ErrorBanner, errorSummary } from "../../src/a8/components/ErrorBanner";
import { ItemList } from "../../src/a8/components/ItemList";
import { StatusBadge } from "../../src/a8/components/StatusBadge";
import type { ApiError, ItemOut } from "../../src/a8/types/api-types";

afterEach(() => {
  cleanup();
});

const ITEMS: ItemOut[] = [
  {
    item_id: "SP001",
    title: "机械键盘 87键 箱说齐全",
    price: "300元",
    condition: "九成新",
    category: "数码",
    price_yuan: 300,
  },
  {
    item_id: "SP007",
    title: "布艺沙发",
    price: "面议",
    condition: "八成新",
    category: "家具",
    price_yuan: null,
  },
];

describe("ItemList", () => {
  it("渲染商品列表，price_yuan 为 null 的 SP007 显示面议", () => {
    render(<ItemList items={ITEMS} loading={false} />);
    const list = screen.getByRole("list", { name: "商品列表" });
    expect(list).toBeTruthy();
    expect(screen.getAllByRole("listitem")).toHaveLength(2);
    expect(screen.getByText("面议")).toBeTruthy();
    expect(screen.getByText("300 元")).toBeTruthy();
  });

  it("加载中只显示加载提示，不渲染列表", () => {
    render(<ItemList items={[]} loading={true} />);
    expect(screen.queryByRole("list")).toBeNull();
    expect(screen.getByText("加载中…")).toBeTruthy();
  });

  it("空数组显示暂无商品", () => {
    render(<ItemList items={[]} loading={false} />);
    expect(screen.getByText("暂无商品")).toBeTruthy();
  });

  it("可选回调 onSelect 被点击时带上 item_id 向上报", () => {
    const onSelect = vi.fn();
    render(<ItemList items={ITEMS} loading={false} onSelect={onSelect} />);
    const buttons = screen.getAllByRole("button", { name: "查看详情" });
    fireEvent.click(buttons[1] as HTMLElement);
    expect(onSelect).toHaveBeenCalledWith("SP007");
  });
});

describe("StatusBadge", () => {
  it("不传 label 时按 JobStatus 给默认文案", () => {
    render(<StatusBadge status="queued" />);
    expect(screen.getByRole("status").textContent).toBe("排队");
  });

  it("传了 label 时优先用 label", () => {
    render(<StatusBadge status="failed" label="示例状态" />);
    expect(screen.getByRole("status").textContent).toBe("示例状态");
  });
});

describe("ErrorBanner", () => {
  it("429 显示等待秒数与 request_id", () => {
    const error: ApiError = {
      code: "rate_limited",
      message: "请求过于频繁，请稍后重试",
      request_id: "req-429-demo",
      retry_after: "2",
    };
    expect(errorSummary(error)).toContain("等待 2 秒后再试");
    render(<ErrorBanner error={error} />);
    const alert = screen.getByRole("alert");
    expect(alert.textContent).toContain("rate_limited");
    expect(alert.textContent).toContain("req-429-demo");
  });

  it("422 显示字段路径 details", () => {
    const error: ApiError = {
      code: "validation_error",
      message: "请求参数校验失败",
      request_id: "req-422-demo",
      details: [{ loc: "item_id", msg: "须匹配 ^SP\\d{3}$", type: "string_pattern_mismatch" }],
    };
    render(<ErrorBanner error={error} />);
    expect(screen.getByRole("alert").textContent).toContain("item_id：须匹配");
  });
});
