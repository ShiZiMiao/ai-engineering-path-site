// A7 类型样例：基础类型、字面量联合、可空/可选、收窄、泛型与 never 类型。
// 只读对照 A5 的字段口径；不写 React、不写构建；纯 TypeScript 源码，离线检查见 check_types.py。

// 基础类型与类型注解
export const sampleItemId: string = "SP001";
export const samplePrices: (number | null)[] = [300, null, 25];

// 字面量联合：取值只能来自这几个字符串（Pydantic 里对应 Literal/角色/状态取值）
export type Role = "viewer" | "support" | "admin";
export type JobStatus = "queued" | "running" | "retrying" | "succeeded" | "failed";
export type AuthMethod = "jwt" | "session";

// 可空：字段一定存在，但值可能是 null（对应 A5 price_yuan: int | None）
export type PriceYuan = number | null;

// 泛型函数：T 是槽位，传入什么类型就返回什么类型
export function first<T>(items: T[]): T | undefined {
  return items[0];
}

// 收窄：判断 status 后，检查器知道剩余分支只剩合法字面量
export function describeStatus(status: JobStatus): string {
  if (status === "failed") {
    return "失败";
  }
  if (status === "succeeded") {
    return "成功";
  }
  return status;
}

// never：穷尽检查的落点；所有合法状态都处理完时才编译通过
export function assertNever(value: never): never {
  throw new Error("unexpected value: " + String(value));
}

// 收窄 + 穷尽检查：漏掉任一 JobStatus 分支时，assertNever(status) 会报错
export function labelStatus(status: JobStatus): string {
  switch (status) {
    case "queued":
      return "排队";
    case "running":
      return "运行中";
    case "retrying":
      return "重试中";
    case "succeeded":
      return "成功";
    case "failed":
      return "失败";
    default:
      return assertNever(status);
  }
}

// 收窄：unknown 先判断再使用，不用 any
export function toText(value: unknown): string {
  if (typeof value === "string") {
    return value;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return "";
}
