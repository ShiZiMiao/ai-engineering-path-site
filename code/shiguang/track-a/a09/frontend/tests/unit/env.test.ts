// A9 Vitest 单元测试源码（可检查源码，未运行；未安装 Node/前端依赖）。
// 测试行为与契约，不锁死实现细节；运行方式见 README 与 RUNS.md。
import { describe, expect, it } from "vitest";

import { apiBase, parseApiBase } from "../../src/env";

describe("parseApiBase", () => {
  it("缺省或空字符串回退为同源 /", () => {
    expect(parseApiBase(undefined)).toBe("/");
    expect(parseApiBase("")).toBe("/");
    expect(parseApiBase("   ")).toBe("/");
  });

  it("接受 http(s) 地址并去掉结尾斜杠", () => {
    expect(parseApiBase("http://127.0.0.1:8771/")).toBe("http://127.0.0.1:8771");
    expect(parseApiBase("https://api.example.test")).toBe("https://api.example.test");
  });

  it("拒绝 javascript: 与其他非法值", () => {
    expect(() => parseApiBase("javascript:alert(1)")).toThrow();
    expect(() => parseApiBase("ftp://127.0.0.1")).toThrow();
    expect(() => parseApiBase("127.0.0.1:8771")).toThrow();
  });

  it("apiBase 读取 import.meta.env.VITE_API_BASE（缺省同源）", () => {
    expect(apiBase()).toBe("/");
  });
});
