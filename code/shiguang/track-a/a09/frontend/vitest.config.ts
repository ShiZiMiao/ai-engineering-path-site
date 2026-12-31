// A9 Vitest 配置（可检查源码，未运行）：jsdom 环境，只跑 tests/unit/ 下的单元测试。
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    include: ["tests/unit/**/*.test.ts", "tests/unit/**/*.test.tsx"],
  },
});
