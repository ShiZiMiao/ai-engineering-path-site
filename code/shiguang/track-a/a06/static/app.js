// A6 原生前端：DOM 渲染、事件委托、fetch + 错误信封 + 加载/失败/取消状态、EventSource + close()。
// 所有接口文本与用户输入都用 textContent 渲染；不拼 HTML 字符串、不引外部脚本。
// 接口约定只消费 A5 已有接口；/api/demo/stream 是 a06 本地教学演示端点（不是 A5 接口或平台接口）。

(function () {
  "use strict";

  var state = {
    session: null,
    itemsLoading: false,
    itemsError: null,
    items: [],
    consultLoading: false,
    consultError: null,
    consultAbort: null,
    itemsAbort: null,
    job: null,
    sse: null,
    sseStatus: "idle",
    demoEs: null,
    demoStatus: "idle",
    seenSeq: new Set(),
  };

  function el(id) {
    return document.getElementById(id);
  }

  // ---------------------------------------------------------------- 状态渲染
  function setText(target, text) {
    target.textContent = text;
  }

  function setStatus(target, text, kind, keepBusy) {
    target.textContent = text;
    if (kind) {
      target.setAttribute("data-state", kind);
    } else {
      target.removeAttribute("data-state");
    }
    if (!keepBusy) {
      target.setAttribute("aria-busy", "false");
    }
  }

  function errorSummary(error) {
    // A5 错误信封：{"error": {"code","message","request_id","details"?}}
    // 429 时 apiFetch 会把响应头 Retry-After 放进 error.retry_after
    var parts = [];
    if (error.code) {
      parts.push("错误：" + error.code);
    }
    if (error.message) {
      parts.push(error.message);
    }
    if (error.details && error.details.length) {
      var fields = error.details.map(function (d) {
        return (d.loc || "") + "：" + (d.msg || "");
      });
      parts.push("字段：" + fields.join("；"));
    }
    if (error.retry_after) {
      parts.push("等待 " + error.retry_after + " 秒后再试");
    }
    if (error.request_id) {
      parts.push("request_id：" + error.request_id);
    }
    return parts.join(" ｜ ");
  }

  async function apiFetch(path, options) {
    const opts = options || {};
    const controller = opts.controller || new AbortController();
    const headers = Object.assign({}, opts.headers || {});
    const fetchOptions = {
      method: opts.method || "GET",
      headers: headers,
      signal: controller.signal,
      credentials: "same-origin",
    };
    if (opts.body !== undefined) {
      headers["Content-Type"] = "application/json";
      fetchOptions.body = JSON.stringify(opts.body);
    }
    try {
      const res = await fetch(path, fetchOptions);
      const text = await res.text();
      let data = null;
      if (text) {
        try {
          data = JSON.parse(text);
        } catch (err) {
          data = null;
        }
      }
      if (res.ok) {
        if (text && data === null) {
          // 2xx 但响应体不是合法 JSON：按响应格式异常处理，不把 null 交给调用方
          return {
            ok: false,
            status: res.status,
            error: {
              code: "invalid_json",
              message: "响应格式异常（不是合法 JSON）",
              request_id: res.headers.get("X-Request-ID") || "",
            },
          };
        }
        return { ok: true, status: res.status, data: data };
      }
      const envelope = data && data.error ? data.error : {
        code: "http_" + res.status,
        message: "请求失败（响应格式异常）",
        request_id: res.headers.get("X-Request-ID") || "",
      };
      const retryAfter = res.headers.get("Retry-After");
      if (retryAfter) {
        envelope.retry_after = retryAfter;
      }
      if (
        res.status === 401 &&
        path.indexOf("/api/v1/auth/") !== 0 &&
        path.indexOf("/api/v1/me") !== 0
      ) {
        handleUnauthorized();
      }
      return { ok: false, status: res.status, error: envelope };
    } catch (err) {
      if (err && err.name === "AbortError") {
        return { ok: false, cancelled: true };
      }
      return {
        ok: false,
        networkError: true,
        error: {
          code: "network_error",
          message: "无法连接服务，请检查 A5 是否已在 127.0.0.1:8769 启动",
          request_id: "",
        },
      };
    }
  }

  // 业务接口 401：清空会话引导、禁用需要角色的按钮，并提示重新登录或先登录
  function handleUnauthorized() {
    var hadSession = Boolean(state.session);
    applySession(null);
    setStatus(el("session-status"), hadSession ? "会话已失效，请重新登录" : "请先登录", "error");
  }

  // ---------------------------------------------------------------- 登录 / 登出 / me
  function applySession(principal) {
    state.session = principal;
    var status = el("session-status");
    if (principal) {
      setStatus(status, "已登录：" + principal.username + "（" + principal.role + "）", "ok");
      el("logout-button").disabled = false;
      // 仅界面引导：服务端 RBAC 仍是最终防线
      el("escalation-button").disabled = principal.role !== "support" && principal.role !== "admin";
      el("escalation-status").textContent =
        principal.role === "support" || principal.role === "admin"
          ? ""
          : "当前账号无转人工权限（需要 support 或 admin）；登录 support 账号后可提交。";
    } else {
      setStatus(status, "未登录");
      el("logout-button").disabled = true;
      el("escalation-button").disabled = true;
      el("escalation-stop-button").disabled = true;
    }
  }

  async function refreshMe() {
    const result = await apiFetch("/api/v1/me");
    if (result.ok) {
      applySession(result.data);
    } else {
      applySession(null);
    }
    return result;
  }

  async function onLoginSubmit(event) {
    event.preventDefault();
    const username = el("username").value.trim();
    const password = el("password").value;
    if (!username || !password) {
      setStatus(el("session-status"), "错误：请输入合成账号与本地占位口令", "error");
      return;
    }
    const button = el("login-button");
    const status = el("session-status");
    button.disabled = true;
    setStatus(status, "正在登录…", null, true);
    status.setAttribute("aria-busy", "true");
    try {
      const result = await apiFetch("/api/v1/auth/session", {
        method: "POST",
        body: { username: username, password: password },
      });
      if (!result.ok) {
        setStatus(status, errorSummary(result.error), "error");
        return;
      }
      el("password").value = "";
      await refreshMe();
    } finally {
      button.disabled = false;
    }
  }

  async function onLogoutClick() {
    const status = el("session-status");
    setStatus(status, "正在登出…", null, true);
    try {
      const result = await apiFetch("/api/v1/auth/logout", { method: "POST" });
      if (result.ok) {
        resetPageState();
        applySession(null);
        setStatus(status, "已登出", "ok");
      } else {
        setStatus(status, errorSummary(result.error), "error");
      }
    } finally {
      el("logout-button").disabled = !state.session;
    }
  }

  // 登出后清空页面状态：关流、取消请求、清空列表与文本、重置按钮
  function resetPageState() {
    stopJobStream(null);
    stopDemoStream(null);
    if (state.itemsAbort) {
      state.itemsAbort.abort();
      state.itemsAbort = null;
    }
    if (state.consultAbort) {
      state.consultAbort.abort();
      state.consultAbort = null;
    }
    state.items = [];
    state.itemsLoading = false;
    state.itemsError = null;
    state.consultLoading = false;
    state.job = null;
    state.seenSeq = new Set();
    setText(el("job-summary"), "");
    el("sse-events").replaceChildren();
    el("demo-events").replaceChildren();
    setText(el("consult-answer"), "");
    setStatus(el("items-status"), "尚未加载");
    setStatus(el("consult-status"), "");
    setStatus(el("item-query-status"), "");
    setText(el("item-query-result"), "");
    setStatus(el("escalation-status"), "");
    setStatus(el("demo-status"), "");
    setText(el("text-demo-output"), "");
    el("items-cancel-button").disabled = true;
    el("consult-cancel-button").disabled = true;
    renderItems();
  }

  // ---------------------------------------------------------------- 商品列表与渲染
  function renderItems() {
    var list = el("item-list");
    var fragment = document.createDocumentFragment();
    if (state.itemsError) {
      var errLi = document.createElement("li");
      errLi.textContent = state.itemsError;
      fragment.appendChild(errLi);
    } else if (!state.items.length) {
      var empty = document.createElement("li");
      empty.textContent = state.itemsLoading ? "加载中…" : "暂无商品";
      fragment.appendChild(empty);
    } else {
      state.items.forEach(function (item) {
        var li = document.createElement("li");
        ["item_id", "title", "condition", "category"].forEach(function (key) {
          var span = document.createElement("span");
          span.textContent = String(item[key]);
          li.appendChild(span);
        });
        var priceSpan = document.createElement("span");
        priceSpan.textContent = item.price_yuan === null ? "价格：面议" : "价格：" + item.price_yuan + " 元";
        li.appendChild(priceSpan);
        var pick = document.createElement("button");
        pick.type = "button";
        pick.textContent = "选中";
        pick.setAttribute("data-item-id", String(item.item_id));
        li.appendChild(pick);
        fragment.appendChild(li);
      });
    }
    list.replaceChildren(fragment);
  }

  async function loadItems() {
    if (state.itemsLoading) {
      return;
    }
    state.itemsLoading = true;
    state.itemsError = null;
    state.items = [];
    renderItems();
    const status = el("items-status");
    const cancelButton = el("items-cancel-button");
    status.setAttribute("aria-busy", "true");
    setStatus(status, "加载中…", null, true);
    cancelButton.disabled = false;
    state.itemsAbort = new AbortController();
    let result;
    try {
      result = await apiFetch("/api/v1/items", { controller: state.itemsAbort });
    } finally {
      cancelButton.disabled = true;
    }
    state.itemsLoading = false;
    if (result.cancelled) {
      setStatus(status, "已取消本次请求", null);
      renderItems();
      return;
    }
    if (!result.ok) {
      state.itemsError = errorSummary(result.error);
      state.items = [];
      setStatus(status, state.itemsError, "error");
      renderItems();
      return;
    }
    state.items = result.data || [];
    state.itemsError = null;
    setStatus(status, "已加载 " + state.items.length + " 件商品", "ok");
    renderItems();
  }

  function onItemsCancel() {
    if (state.itemsAbort) {
      state.itemsAbort.abort();
    }
  }

  function updateConsultItem(value) {
    var target = el("consult-item-id");
    var escalationTarget = el("escalation-item-id");
    if (target && value) {
      target.value = value;
    }
    if (escalationTarget && value) {
      escalationTarget.value = value;
    }
  }

  function onItemListClick(event) {
    var target = event.target.closest("[data-item-id]");
    if (!target) {
      return;
    }
    updateConsultItem(target.getAttribute("data-item-id"));
    setStatus(el("consult-status"), "已选中 " + target.getAttribute("data-item-id"), "ok");
  }

  async function onQuerySubmit(event) {
    event.preventDefault();
    const itemId = el("query-item-id").value.trim();
    const status = el("item-query-status");
    const resultNode = el("item-query-result");
    if (!itemId) {
      setStatus(status, "错误：请输入商品编号", "error");
      return;
    }
    setText(resultNode, "");
    status.setAttribute("aria-busy", "true");
    setStatus(status, "查询中…", null, true);
    try {
      const result = await apiFetch("/api/v1/items/" + encodeURIComponent(itemId));
      if (!result.ok) {
        setStatus(status, errorSummary(result.error), "error");
        return;
      }
      const item = result.data;
      if (!item || typeof item !== "object") {
        setStatus(status, "响应格式异常：缺少商品数据", "error");
        return;
      }
      setStatus(status, "查询成功", "ok");
      setText(
        resultNode,
        item.item_id + " ｜ " + item.title + " ｜ " + item.condition + " ｜ " +
          item.category + " ｜ " + (item.price_yuan === null ? "面议" : item.price_yuan + " 元")
      );
    } finally {
      status.setAttribute("aria-busy", "false");
    }
  }

  // ---------------------------------------------------------------- 咨询（教学桩）
  async function onConsultSubmit(event) {
    event.preventDefault();
    if (state.consultLoading) {
      return;
    }
    const itemId = el("consult-item-id").value.trim();
    const question = el("consult-question").value.trim();
    const status = el("consult-status");
    const cancelButton = el("consult-cancel-button");
    if (!question) {
      setStatus(status, "错误：请输入问题", "error");
      return;
    }
    state.consultLoading = true;
    setText(el("consult-answer"), "");
    cancelButton.disabled = false;
    status.setAttribute("aria-busy", "true");
    setStatus(status, "加载中…", null, true);
    state.consultAbort = new AbortController();
    try {
      const result = await apiFetch("/api/v1/consultations", {
        method: "POST",
        body: { item_id: itemId, question: question },
        controller: state.consultAbort,
      });
      if (result.cancelled) {
        setStatus(status, "已取消本次请求", null);
        return;
      }
      if (!result.ok) {
        setStatus(status, errorSummary(result.error), "error");
        return;
      }
      const answer = result.data && typeof result.data.answer === "string" ? result.data.answer : "";
      if (!answer) {
        setStatus(status, "响应格式异常：缺少回复文本", "error");
        return;
      }
      setStatus(status, "已收到教学桩回复（不是模型输出）", "ok");
      setText(el("consult-answer"), answer);
    } finally {
      state.consultLoading = false;
      cancelButton.disabled = true;
    }
  }

  function onConsultCancel() {
    if (state.consultAbort) {
      state.consultAbort.abort();
    }
  }

  // ---------------------------------------------------------------- 转人工 + SSE
  function makeIdempotencyKey() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    return "a06-" + Date.now() + "-" + Math.random().toString(36).slice(2, 10);
  }

  function appendEventLine(listId, text) {
    var list = el(listId);
    var li = document.createElement("li");
    li.textContent = text;
    list.appendChild(li);
  }

  function stopJobStream(reason) {
    if (state.sse) {
      state.sse.close();
      state.sse = null;
    }
    state.sseStatus = "closed";
    el("escalation-stop-button").disabled = true;
    if (reason) {
      setStatus(el("escalation-status"), reason, null);
    }
  }

  function handleJobEvent(payload) {
    if (state.seenSeq.has(payload.seq)) {
      return;
    }
    state.seenSeq.add(payload.seq);
    var parts = ["seq=" + payload.seq, "status=" + payload.status, "attempts=" + payload.attempts];
    if (payload.wait_ms !== undefined && payload.wait_ms !== null) {
      parts.push("wait_ms=" + payload.wait_ms);
    }
    if (payload.error_code) {
      parts.push("error_code=" + payload.error_code);
    }
    if (payload.request_id) {
      parts.push("request_id=" + payload.request_id);
    }
    appendEventLine("sse-events", parts.join(" ｜ "));
    setStatus(el("escalation-status"), "收到事件：" + payload.status, null);
    if (payload.status === "succeeded") {
      stopJobStream("任务完成（succeeded），已关闭事件流");
    } else if (payload.status === "failed") {
      stopJobStream("任务失败（failed）：" + (payload.error_code || "未知错误") + "，已关闭事件流");
    }
  }

  function startJobStream(jobId) {
    stopJobStream(null);
    state.seenSeq = new Set();
    el("sse-events").replaceChildren();
    setStatus(el("escalation-status"), "正在连接事件流…", null, true);
    el("escalation-status").setAttribute("aria-busy", "true");
    el("escalation-stop-button").disabled = false;
    var es = new EventSource("/api/v1/jobs/" + encodeURIComponent(jobId) + "/events");
    state.sse = es;
    es.onopen = function () {
      setStatus(el("escalation-status"), "事件流已连接：job_id=" + jobId, null, true);
    };
    es.onmessage = function (message) {
      var raw = message.data;
      if (raw === "[DONE]") {
        setStatus(el("escalation-status"), "已收到 [DONE]，事件流结束（已关闭连接）", "ok");
        stopJobStream(null);
        return;
      }
      var payload;
      try {
        payload = JSON.parse(raw);
      } catch (err) {
        appendEventLine("sse-events", "无法解析事件：非 JSON 数据");
        return;
      }
      handleJobEvent(payload);
    };
    es.onerror = function () {
      // EventSource 不暴露 HTTP 状态码；未登录/会话过期与网络断开都只能在这里与 /me 提示
      if (state.sse === es) {
        stopJobStream("事件流中断或未登录：请确认已登录且 A5 已启动，可重试");
      }
    };
  }

  async function onCreateEscalation(event) {
    event.preventDefault();
    const itemId = el("escalation-item-id").value.trim();
    const reason = el("escalation-reason").value.trim();
    const status = el("escalation-status");
    const button = el("escalation-button");
    if (!reason) {
      setStatus(status, "错误：请输入转人工原因", "error");
      return;
    }
    button.disabled = true;
    setStatus(status, "正在创建转人工任务…", null, true);
    try {
      const result = await apiFetch("/api/v1/escalations", {
        method: "POST",
        headers: { "Idempotency-Key": makeIdempotencyKey() },
        body: { item_id: itemId, reason: reason },
      });
      if (!result.ok) {
        setStatus(status, errorSummary(result.error), "error");
        return;
      }
      var data = result.data;
      if (!data || typeof data.job_id !== "string") {
        setStatus(status, "响应格式异常：缺少 job_id", "error");
        return;
      }
      state.job = data;
      setText(
        el("job-summary"),
        "job_id=" + data.job_id + " ｜ status=" + data.status + " ｜ replayed=" + data.replayed
      );
      startJobStream(data.job_id);
    } finally {
      const role = state.session ? state.session.role : "";
      button.disabled = !(role === "support" || role === "admin");
    }
  }

  function onStopJobClick() {
    stopJobStream("已停止接收（连接已关闭）");
  }

  // ---------------------------------------------------------------- 教学演示流式端点
  function stopDemoStream(reason) {
    if (state.demoEs) {
      state.demoEs.close();
      state.demoEs = null;
    }
    state.demoStatus = "closed";
    el("demo-stream-stop-button").disabled = true;
    if (reason) {
      setStatus(el("demo-status"), reason, null);
    }
  }

  function startDemoStream() {
    stopDemoStream(null);
    el("demo-events").replaceChildren();
    setStatus(el("demo-status"), "正在连接演示端点…", null, true);
    el("demo-status").setAttribute("aria-busy", "true");
    el("demo-stream-stop-button").disabled = false;
    // 教学演示端点，不是 A5 接口或平台接口
    var es = new EventSource("/api/demo/stream");
    state.demoEs = es;
    es.onopen = function () {
      setStatus(el("demo-status"), "演示连接已建立，逐块接收中…", null, true);
    };
    es.onmessage = function (message) {
      if (message.data === "[DONE]") {
        setStatus(el("demo-status"), "收到 [DONE]，已关闭连接（教学演示端点结束）", "ok");
        stopDemoStream(null);
        return;
      }
      var payload;
      try {
        payload = JSON.parse(message.data);
      } catch (err) {
        appendEventLine("demo-events", "无法解析事件：非 JSON 数据");
        return;
      }
      appendEventLine("demo-events", "seq=" + payload.seq + " ｜ " + payload.text);
    };
    es.onerror = function () {
      if (state.demoEs === es) {
        stopDemoStream("演示连接中断（已关闭）；可重新开始");
      }
    };
  }

  function onStopDemoClick() {
    stopDemoStream("已停止演示流式（连接已关闭）");
  }

  // ---------------------------------------------------------------- 安全渲染对照（本机教学）
  function onTextDemoSubmit(event) {
    event.preventDefault();
    var raw = el("text-demo-input").value;
    el("text-demo-output").textContent = raw;
  }

  // ---------------------------------------------------------------- 绑定
  function init() {
    el("login-form").addEventListener("submit", onLoginSubmit);
    el("logout-button").addEventListener("click", onLogoutClick);
    el("load-items-button").addEventListener("click", loadItems);
    el("items-cancel-button").addEventListener("click", onItemsCancel);
    el("item-list").addEventListener("click", onItemListClick);
    el("item-query-form").addEventListener("submit", onQuerySubmit);
    el("consult-form").addEventListener("submit", onConsultSubmit);
    el("consult-cancel-button").addEventListener("click", onConsultCancel);
    el("escalation-form").addEventListener("submit", onCreateEscalation);
    el("escalation-stop-button").addEventListener("click", onStopJobClick);
    el("demo-stream-button").addEventListener("click", startDemoStream);
    el("demo-stream-stop-button").addEventListener("click", onStopDemoClick);
    el("text-demo-form").addEventListener("submit", onTextDemoSubmit);
    window.addEventListener("beforeunload", function () {
      stopJobStream(null);
      stopDemoStream(null);
    });
    renderItems();
    refreshMe();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
