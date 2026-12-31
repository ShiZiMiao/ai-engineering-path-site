// A8 提问 hook：提交 A5 的 /api/v1/consultations（教学桩回复，不是模型输出）。
// 表单先走 A7 的 validateConsultForm 做提前提示，服务端 Pydantic 的 422 仍是最终防线。
// 与 useApi 的分工：useApi 是“挂载/依赖变化即请求”的读取型 hook；提问是“用户提交才请求”的写操作，
// 所以这里用 useState/useRef/useCallback 自己管 state、formErrors、submit、cancel、reset，
// 并用 useEffect 在组件卸载时 abort() 清理悬空请求。

import { useCallback, useEffect, useRef, useState } from "react";

import { apiFetch } from "../api/client";
import { A5_ENDPOINTS } from "../api/endpoints";
import { isConsultationResponse } from "../api/guards";
import { validateConsultForm } from "../types/form-types";
import type { ConsultForm } from "../types/form-types";
import type { ViewState } from "../types/view-state";

export interface UseConsultationResult {
  state: ViewState<{ answer: string; stub: boolean }>;
  formErrors: string[];
  submit: (form: ConsultForm) => Promise<void>;
  cancel: () => void;
  reset: () => void;
}

export function useConsultation(): UseConsultationResult {
  const [state, setState] = useState<ViewState<{ answer: string; stub: boolean }>>({
    status: "idle",
  });
  const [formErrors, setFormErrors] = useState<string[]>([]);
  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      controllerRef.current?.abort();
      controllerRef.current = null;
    };
  }, []);

  const submit = useCallback(async (form: ConsultForm): Promise<void> => {
    const errors = validateConsultForm(form);
    setFormErrors(errors);
    if (errors.length > 0) {
      return;
    }
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setState({ status: "loading" });
    const result = await apiFetch(A5_ENDPOINTS.consultations, isConsultationResponse, {
      method: "POST",
      body: form,
      signal: controller.signal,
    });
    if (controllerRef.current !== controller) {
      return;
    }
    controllerRef.current = null;
    if (result.ok) {
      setState({
        status: "success",
        data: { answer: result.data.answer, stub: result.data.stub },
      });
      return;
    }
    if ("cancelled" in result) {
      setState({ status: "cancelled" });
      return;
    }
    setState({ status: "error", error: result.error });
  }, []);

  const cancel = useCallback(() => {
    controllerRef.current?.abort();
  }, []);

  const reset = useCallback(() => {
    controllerRef.current?.abort();
    controllerRef.current = null;
    setState({ status: "idle" });
    setFormErrors([]);
  }, []);

  return { state, formErrors, submit, cancel, reset };
}
