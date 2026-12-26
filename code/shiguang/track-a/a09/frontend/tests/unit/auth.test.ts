// A9 Vitest 单元测试源码（可检查源码，未运行）。
// 关注令牌存储、凭据模式、401 提示、登录/登出（消费 A7 表单类型与 A8 接口类型）与"不触碰本地存储"：
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  authHeaders,
  clearAccessToken,
  credentialsMode,
  getAccessToken,
  loginWithSession,
  logout,
  onUnauthorized,
  setAccessToken,
  unauthorizedMessage,
} from "../../src/auth";

afterEach(() => {
  clearAccessToken();
  vi.unstubAllGlobals();
});

describe("access token in memory", () => {
  it("set/get/clear 只改内存变量", () => {
    expect(getAccessToken()).toBeNull();
    setAccessToken("mock-token-constructed");
    expect(getAccessToken()).toBe("mock-token-constructed");
    clearAccessToken();
    expect(getAccessToken()).toBeNull();
  });

  it("authHeaders 只在有令牌时给出 Authorization: Bearer", () => {
    expect(authHeaders(null)).toEqual({});
    expect(authHeaders("mock-token-constructed")).toEqual({
      Authorization: "Bearer mock-token-constructed",
    });
  });

  it("不触碰 localStorage/sessionStorage", () => {
    const getItem = vi.fn();
    const setItem = vi.fn();
    vi.stubGlobal("localStorage", { getItem, setItem });
    setAccessToken("mock-token-constructed");
    authHeaders();
    clearAccessToken();
    expect(setItem).not.toHaveBeenCalled();
    expect(getItem).not.toHaveBeenCalled();
  });
});

describe("credentials and 401", () => {
  it("同源用 same-origin，跨源用 include", () => {
    expect(credentialsMode(false)).toBe("same-origin");
    expect(credentialsMode(true)).toBe("include");
  });

  it("401 两种提示区分未登录与会话/令牌失效", () => {
    expect(unauthorizedMessage(false)).toBe("请先登录");
    expect(unauthorizedMessage(true)).toBe("会话已失效，请重新登录");
  });

  it("onUnauthorized 清内存令牌并引导重新登录", () => {
    setAccessToken("mock-token-constructed");
    const action = onUnauthorized(true);
    expect(getAccessToken()).toBeNull();
    expect(action.clearToken).toBe(true);
    expect(action.message).toBe("会话已失效，请重新登录");
    expect(action.redirectToLogin).toBe(true);
  });
});

describe("login and logout", () => {
  it("loginWithSession 先把表单交给 A7 validateLoginForm，不合法就不发请求", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    const result = await loginWithSession({ username: "a", password: "" });
    expect(result.ok).toBe(false);
    if (!result.ok && "error" in result) {
      expect(result.error.code).toBe("invalid_form");
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("loginWithSession 成功时返回 SessionResponse 并清掉内存令牌", async () => {
    setAccessToken("stale-token");
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({ username: "buyer_demo", role: "viewer", tenant_id: "tenant_a", expires_in: 1800 }),
        { status: 200, headers: { "X-Request-ID": "req-login-12345" } },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    const result = await loginWithSession({ username: "buyer_demo", password: "password" });
    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.data.username).toBe("buyer_demo");
      expect(result.data.role).toBe("viewer");
    }
    expect(getAccessToken()).toBeNull();
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(init.credentials).toBe("same-origin");
    const body = JSON.parse(String(init.body)) as { username: string; password: string };
    expect(body.username).toBe("buyer_demo");
  });

  it("loginWithSession 失败时把 A5 错误信封转成 ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "invalid_credentials",
              message: "用户名或密码错误",
              request_id: "req-login-bad",
            },
          }),
          { status: 401 },
        ),
      ),
    );
    const result = await loginWithSession({ username: "buyer_demo", password: "wrong" });
    expect(result.ok).toBe(false);
    if (!result.ok && "error" in result) {
      expect(result.error.code).toBe("invalid_credentials");
      expect(result.error.request_id).toBe("req-login-bad");
    }
  });

  it("logout 先清内存令牌再请求 /api/v1/auth/logout", async () => {
    setAccessToken("mock-token-constructed");
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const result = await logout();
    expect(result.ok).toBe(true);
    expect(getAccessToken()).toBeNull();
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/auth/logout");
    expect((init.headers as Record<string, string>).Authorization).toBe(
      "Bearer mock-token-constructed",
    );
  });
});
