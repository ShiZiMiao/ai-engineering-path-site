// A9 Vitest 单元测试源码（可检查源码，未运行）：
// 直接消费 A8 的 apiFetch<T>（只读副本 src/a8/api/client.ts）与 A7 的类型（ItemOut、ApiResult<T>），
// 验证 A7/A8 承诺的“A9 联调测试会消费这些类型”确实落到测试里。
import { afterEach, describe, expect, it, vi } from "vitest";

import { apiFetch } from "../../src/a8/api/client";
import { isItemOutArray } from "../../src/a8/api/guards";
import type { ItemOut } from "../../src/a8/types/api-types";

afterEach(() => {
  vi.unstubAllGlobals();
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

describe("apiFetch typed contract", () => {
  it("成功分支：data 通过守卫收窄为 ItemOut[]，SP007 的 price_yuan 为 null", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(ITEMS), {
          status: 200,
          headers: { "Content-Type": "application/json", "X-Request-ID": "req-items-ok" },
        }),
      ),
    );
    const result = await apiFetch("/api/v1/items", isItemOutArray);
    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.status).toBe(200);
      expect(result.data).toHaveLength(2);
      const lenient = result.data.find((item) => item.item_id === "SP007");
      expect(lenient?.price_yuan).toBeNull();
    }
  });

  it("形状不对：返回 invalid_shape，不把坏数据当 ItemOut[] 用", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify([{ item_id: "SP001", priceYuan: 300 }]), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
    const result = await apiFetch("/api/v1/items", isItemOutArray);
    expect(result.ok).toBe(false);
    if (!result.ok && "error" in result) {
      expect(result.error.code).toBe("invalid_shape");
    }
  });

  it("429：Retry-After 响应头写入 retry_after，错误信封进 ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "rate_limited",
              message: "请求过于频繁，请稍后重试",
              request_id: "req-rate-429",
            },
          }),
          { status: 429, headers: { "Retry-After": "2" } },
        ),
      ),
    );
    const result = await apiFetch("/api/v1/items", isItemOutArray);
    expect(result.ok).toBe(false);
    if (!result.ok && "error" in result) {
      expect(result.error.code).toBe("rate_limited");
      expect(result.error.retry_after).toBe("2");
      expect(result.error.request_id).toBe("req-rate-429");
    }
  });

  it("路径不在 A5 白名单：不 fetch，返回 path_not_allowed", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    const result = await apiFetch("/api/v2/items", isItemOutArray);
    expect(fetchMock).not.toHaveBeenCalled();
    expect(result.ok).toBe(false);
    if (!result.ok && "error" in result) {
      expect(result.error.code).toBe("path_not_allowed");
    }
  });

  it("取消分支：AbortError 返回 cancelled，不算失败", async () => {
    const abortError = new Error("aborted");
    abortError.name = "AbortError";
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(abortError));
    const result = await apiFetch("/api/v1/items", isItemOutArray);
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect("cancelled" in result).toBe(true);
    }
  });
});
