// A9 Vitest 单元测试源码（可检查源码，未运行）。
// 覆盖类型白名单、1 MiB 上限、空文件、文件名清洗与 FormData 字段：
import { describe, expect, it } from "vitest";

import {
  ALLOWED_UPLOAD_FIELDS,
  MAX_UPLOAD_BYTES,
  buildUploadForm,
  cleanFilename,
  validateUpload,
} from "../../src/upload";

describe("validateUpload", () => {
  it("接受合法 PNG/JPEG/WebP", () => {
    expect(validateUpload({ name: "item-photo.png", type: "image/png", size: 2048 })).toEqual({
      ok: true,
    });
    expect(validateUpload({ name: "a.jpg", type: "image/jpeg", size: 1024 })).toEqual({ ok: true });
    expect(validateUpload({ name: "a.webp", type: "image/webp", size: 100 })).toEqual({ ok: true });
  });

  it("拒绝错误类型", () => {
    const result = validateUpload({ name: "notes.txt", type: "text/plain", size: 64 });
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.errors[0]?.field).toBe("file");
    }
  });

  it("拒绝超过 1 MiB 的文件", () => {
    expect(MAX_UPLOAD_BYTES).toBe(1048576);
    const result = validateUpload({ name: "big.png", type: "image/png", size: 1048577 });
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.errors.some((e) => e.field === "file" && e.message.includes("1 MiB"))).toBe(true);
    }
  });

  it("恰好 1 MiB 通过", () => {
    expect(validateUpload({ name: "ok.png", type: "image/png", size: 1048576 })).toEqual({
      ok: true,
    });
  });

  it("拒绝空文件与空文件名", () => {
    expect(validateUpload({ name: "empty.png", type: "image/png", size: 0 }).ok).toBe(false);
    expect(validateUpload({ name: "   ", type: "image/png", size: 10 }).ok).toBe(false);
  });

  it("purpose 超过 100 字节报错", () => {
    const result = validateUpload(
      { name: "a.png", type: "image/png", size: 10 },
      "p".repeat(101),
    );
    expect(result.ok).toBe(false);
  });
});

describe("filename and form", () => {
  it("cleanFilename 去掉路径部分，只留文件名", () => {
    expect(cleanFilename("../../etc/passwd.png")).toBe("passwd.png");
    expect(cleanFilename("C:\\tmp\\item-photo.png")).toBe("item-photo.png");
    expect(cleanFilename("item-photo.png")).toBe("item-photo.png");
  });

  it("字段只允许 file 与 purpose，且 buildUploadForm 不手设 Content-Type", () => {
    expect(ALLOWED_UPLOAD_FIELDS).toEqual(["file", "purpose"]);
    const blob = new Blob([new Uint8Array([1, 2, 3])], { type: "image/png" });
    const form = buildUploadForm(blob, "../../item-photo.png", "item_photo");
    expect(form.get("purpose")).toBe("item_photo");
    const uploaded = form.get("file");
    expect(uploaded).toBeInstanceOf(File);
    if (uploaded instanceof File) {
      expect(uploaded.name).toBe("item-photo.png");
    }
    expect("Content-Type" in form).toBe(false);
  });
});
