// A8 提问页：受控表单（字段名取自 A6：item_id/question）+ A7 validateConsultForm 提前提示 + useConsultation。
// 服务端 A5 返回教学桩回复（stub=true），页面标注“教学桩回复，不是模型输出”；422 仍是最终防线。

import { useState } from "react";

import { StateView } from "../components/StateView";
import { useConsultation } from "../hooks/useConsultation";
import type { ConsultForm } from "../types/form-types";

export function ConsultPage() {
  const [form, setForm] = useState<ConsultForm>({ item_id: "SP001", question: "" });
  const { state, formErrors, submit, cancel, reset } = useConsultation();
  const loading = state.status === "loading";

  const onSubmit = (event: { preventDefault: () => void }): void => {
    event.preventDefault();
    void submit(form);
  };

  return (
    <section aria-labelledby="consult-heading">
      <h2 id="consult-heading">提问</h2>
      <form onSubmit={onSubmit}>
        <label htmlFor="consult-item-id">商品编号</label>
        <input
          id="consult-item-id"
          name="item_id"
          value={form.item_id}
          onChange={(event) => setForm({ ...form, item_id: event.target.value })}
        />
        <label htmlFor="consult-question">问题</label>
        <textarea
          id="consult-question"
          name="question"
          maxLength={200}
          value={form.question}
          onChange={(event) => setForm({ ...form, question: event.target.value })}
        />
        <button type="submit" disabled={loading}>
          {loading ? "提交中…" : "提交问题"}
        </button>
        <button type="button" onClick={cancel} disabled={!loading}>
          取消
        </button>
        <button type="button" onClick={reset}>
          重置
        </button>
      </form>
      {formErrors.length > 0 ? (
        <ul role="alert">
          {formErrors.map((message) => (
            <li key={message}>{message}</li>
          ))}
        </ul>
      ) : null}
      <StateView
        state={state}
        onRetry={() => void submit(form)}
        renderData={(data) => (
          <div>
            <p>{data.answer}</p>
            <p>{data.stub ? "教学桩回复，不是模型输出" : "模型回复"}</p>
          </div>
        )}
      />
    </section>
  );
}
