// A9 上传前端校验（教学源码，未运行）：
// - 类型白名单只允许 image/png、image/jpeg、image/webp；单文件 <= 1 MiB；文件名去路径、非空；
// - 返回 {ok:true} 或 {ok:false, errors:[{field,message}]}；前端校验只做提前提示，服务端 422 仍是最后防线；
// - buildUploadForm 用 FormData 追加 file/purpose；不手设 Content-Type（让浏览器自动生成 boundary）。

export const MAX_UPLOAD_BYTES = 1048576; // 1 MiB
export const ALLOWED_UPLOAD_TYPES = ["image/png", "image/jpeg", "image/webp"] as const;
export const ALLOWED_UPLOAD_FIELDS = ["file", "purpose"] as const;

export interface UploadFileLike {
  name: string;
  type: string;
  size: number;
}

export interface UploadFieldError {
  field: string;
  message: string;
}

export type UploadValidation = { ok: true } | { ok: false; errors: UploadFieldError[] };

export function cleanFilename(raw: string): string {
  const base = raw.replace(/\\/g, "/").split("/").pop() ?? "";
  return base.trim().slice(0, 120);
}

export function validateUpload(file: UploadFileLike, purpose?: string): UploadValidation {
  const errors: UploadFieldError[] = [];
  if (!cleanFilename(file.name)) {
    errors.push({ field: "file", message: "缺少文件名" });
  }
  if (!(ALLOWED_UPLOAD_TYPES as readonly string[]).includes(file.type)) {
    errors.push({ field: "file", message: "只接受 image/png、image/jpeg、image/webp" });
  }
  if (file.size <= 0) {
    errors.push({ field: "file", message: "文件不能为空" });
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    errors.push({ field: "file", message: "文件超过上限 1 MiB（1048576 字节）" });
  }
  if (purpose !== undefined && purpose.length > 100) {
    errors.push({ field: "purpose", message: "purpose 最长 100 字节" });
  }
  return errors.length === 0 ? { ok: true } : { ok: false, errors };
}

export function buildUploadForm(file: Blob, filename: string, purpose?: string): FormData {
  const form = new FormData();
  form.append("file", file, cleanFilename(filename));
  if (purpose) {
    form.append("purpose", purpose);
  }
  return form;
}
