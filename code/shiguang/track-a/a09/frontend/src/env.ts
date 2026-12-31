// A9 前端公开配置解析：只读取 import.meta.env.VITE_API_BASE（公开配置，不能放密钥）。
// 缺省返回同源 "/"；只接受 http(s)://... 或 "/"；VITE_ 变量会被打进前端包，不能放密钥、token 或密码。
// import.meta.env 由构建工具注入；本文件不安装工具链、不运行，只供阅读与静态校验。

interface A09ImportMetaEnv {
  readonly VITE_API_BASE?: string;
}

export function parseApiBase(value: string | undefined): string {
  const raw = (value ?? "").trim();
  if (!raw || raw === "/") {
    return "/";
  }
  if (/^https?:\/\/[^\s/]+/.test(raw)) {
    return raw.replace(/\/+$/, "");
  }
  throw new Error("VITE_API_BASE 必须是 http(s):// 开头的地址或 /");
}

export function apiBase(): string {
  const env = (import.meta as unknown as { env?: A09ImportMetaEnv }).env;
  return parseApiBase(env?.VITE_API_BASE);
}
