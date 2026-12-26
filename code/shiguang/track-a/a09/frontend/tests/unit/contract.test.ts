// A9 Vitest 单元测试源码（可检查源码，未运行）。
// 把 fixtures/api-contract.json 读入后对照 frontend/src/contract.ts 的常量：
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import {
  A5_ENDPOINTS,
  A5_ERROR_CODES,
  A5_MODELS,
  MOCK_ENDPOINTS,
} from "../../src/contract";

interface ContractFixture {
  endpoints: Array<{ method: string; path: string }>;
  models: Record<string, string[]>;
  error_codes: Record<string, number>;
  mock_only_endpoints: string[];
}

const contract = JSON.parse(
  readFileSync(join(__dirname, "..", "..", "..", "fixtures", "api-contract.json"), "utf-8"),
) as ContractFixture;

describe("contract constants", () => {
  it("契约里的每条路径都能在 A5_ENDPOINTS 里找到对应常量构造", () => {
    const known = new Set<string>([
      A5_ENDPOINTS.healthz,
      A5_ENDPOINTS.token,
      A5_ENDPOINTS.session,
      A5_ENDPOINTS.logout,
      A5_ENDPOINTS.me,
      A5_ENDPOINTS.items,
      A5_ENDPOINTS.consultations,
      A5_ENDPOINTS.escalations,
      A5_ENDPOINTS.labError,
      A5_ENDPOINTS.item("SP001"),
      A5_ENDPOINTS.job("job-000000000001"),
      A5_ENDPOINTS.jobEvents("job-000000000001"),
    ]);
    for (const endpoint of contract.endpoints) {
      const rendered = endpoint.path
        .replace("{item_id}", "SP001")
        .replace("{job_id}", "job-000000000001");
      expect(known.has(rendered)).toBe(true);
    }
  });

  it("参数化路径使用 encodeURIComponent", () => {
    expect(A5_ENDPOINTS.item("a/b c")).toBe("/api/v1/items/a%2Fb%20c");
    expect(A5_ENDPOINTS.job("job/1")).toBe("/api/v1/jobs/job%2F1");
  });

  it("错误码是 A5 契约错误码的子集", () => {
    for (const code of A5_ERROR_CODES) {
      expect(Object.keys(contract.error_codes)).toContain(code);
    }
  });

  it("模型名与契约一致", () => {
    for (const model of A5_MODELS) {
      expect(Object.keys(contract.models)).toContain(model);
    }
  });

  it("mock 上传端点不在 A5 契约里，但已在 mock_only_endpoints 中声明", () => {
    const contractPaths = contract.endpoints.map((e) => e.path);
    expect(contractPaths).not.toContain(MOCK_ENDPOINTS.uploads);
    expect(contract.mock_only_endpoints).toContain("POST /api/v1/mock/uploads");
  });
});
