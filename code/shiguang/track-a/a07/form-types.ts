// A6 页面表单字段类型（字段名取自 a06/static/index.html 与 app.js，不新增字段）。
// 表单值在页面里都是字符串；长度/正则/空值由运行时校验函数与 A5 Pydantic 把关。
// 纯 TypeScript 源码：不写页面 UI、不写 React；Python 离线检查只核对函数名/字段名，不执行本文件逻辑。

export interface LoginForm {
  username: string;
  password: string;
}

export interface ConsultForm {
  item_id: string;
  question: string;
}

export interface EscalationForm {
  item_id: string;
  reason: string;
}

// 与 A5 ConsultationRequest.item_id / EscalationRequest.item_id 的 Field(pattern=...) 对应
export const ITEM_ID_PATTERN = /^SP\d{3}$/;
export const USERNAME_PATTERN = /^[a-z0-9_]+$/;

// 三个校验函数都先 trim() 所有字段（对齐 A5 StrictModel 的 str_strip_whitespace=True），
// 再按 A5 的 Field 约束检查长度与正则；返回错误信息数组，空数组表示通过。
export function validateLoginForm(form: LoginForm): string[] {
  const errors: string[] = [];
  const username = form.username.trim();
  const password = form.password.trim();
  if (username.length < 3 || username.length > 32 || !USERNAME_PATTERN.test(username)) {
    errors.push("username 长度须在 3–32 之间，且只含小写字母、数字、下划线");
  }
  if (password.length < 1 || password.length > 200) {
    errors.push("password 长度须在 1–200 之间");
  }
  return errors;
}

export function validateConsultForm(form: ConsultForm): string[] {
  const errors: string[] = [];
  const itemId = form.item_id.trim();
  if (!ITEM_ID_PATTERN.test(itemId)) {
    errors.push("item_id 须匹配 SP 加三位数字（如 SP001）");
  }
  const question = form.question.trim();
  if (question.length < 1 || question.length > 200) {
    errors.push("question 长度须在 1–200 之间");
  }
  return errors;
}

export function validateEscalationForm(form: EscalationForm): string[] {
  const errors: string[] = [];
  const itemId = form.item_id.trim();
  if (!ITEM_ID_PATTERN.test(itemId)) {
    errors.push("item_id 须匹配 SP 加三位数字（如 SP001）");
  }
  const reason = form.reason.trim();
  if (reason.length < 1 || reason.length > 200) {
    errors.push("reason 长度须在 1–200 之间");
  }
  return errors;
}
