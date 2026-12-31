# 第 61 章运行记录

| 日期 | 命令 | 端点/模型 | 读数/结果 | 状态 |
|---|---|---|---|---|
| 2026-12-17 | 正文 CJK 统计 | — | 主编口径 8,312 → 删减 38 字（约 8,274）；本仓 CJK 口径 7,908（§1–§8，不含章末块）；章末块 1,226；§5 1,350 | 已统计（grep 口径） |
| 2026-12-23 | `python demo_server.py --port 8767` + `streamlit run app.py --server.address 127.0.0.1 --server.port 8503`（Windows 11 无头 Chrome CDP） | 教学回放 8767 | 标题/侧栏（base/model、不显示 key）、空状态 3 问题、3 轮对话（SP001 还在吗/能便宜点吗/成色怎么样）、Markdown 渲染、敏感问题转人工、清空、F5 丢历史、双标签页互不相通 全部通过 | 通过（调度方实跑） |
| 2026-12-23 | `pytest` | 离线 | 17 passed in 5.36s | 通过（调度方实跑） |
| 2026-12-23 | `ruff check .` / `ruff format --check .` / `compileall` | 离线 | All checks passed / 13 files already formatted / compile-ok | 通过（调度方实跑） |
| 2026-12-23 | `quarto render book` | 全书 | 本地通过（`_book/index.html`） | 通过（调度方本地） |
| 2026-12-23 | 停掉 `demo_server` → 发“能便宜点吗” → 重启后清空继续 | 教学回放 8767 | 页面出现 `调用失败：0 connection_error…` + “检查 demo_server”；重启后清空再发 SP001 只得到 1 条 assistant，无重复 | 通过（调度方实跑） |
| 2026-12-23 | Ollama 真机（Windows 11 CPU，Ollama 0.40.25，qwen2.5:0.5b） | OpenAI 兼容 `/v1/chat/completions` | `chat_client.chat` 返回 `1+1等于2。`；1.64 s；prompt 39 / completion 7 | 通过（调度方实跑） |
| 2026-12-23 | CI `ch61.yml` | GitHub Actions | 最近发布批次含该章 workflow；本轮本地工程门通过 | 通过（见 CI） |
| — | macOS | — | CI `macos-latest`（2026-12-23）通过 `pytest`/`ruff`/`format`/`compileall`；macOS 上 Streamlit 浏览器 UI 与 `.env` 重启未实测 | 代码门已验证 |

## 字数与节长

- 主编口径 8,312 → 删减 38 字（约 8,274）；本仓 CJK 口径 7,908（§1–§8，不含章末块），在 7,900–8,300 内。
- §5 1,350 字，未到 1,500；无需额外记录。
- 章末“本章练习与验收”1,226 字；全文 9,134 字。
- 口径：`grep -oP '[\x{4e00}-\x{9fff}]' | wc -l`，与第 23/24 章一致。

## 说明

- 本表只记录实际跑过的命令与结果；未跑项保留“未验证”。
- `demo_server.py` 的 `usage` 是教学估算（CJK 1 token、其他约 4 字符 1 token），不是账单。
- 手动 UI 清单见 `CHECKLIST.md`；浏览器实测脚本 `scripts/ui_checklist_e2e.py`。
- 依赖 `streamlit==1.68.0`（`pip show streamlit` 核对通过）。
- 第 2–5 轮改动（多轮历史解析商品编号、敏感词、Markdown）已由本轮 3 轮对话与敏感问题实测覆盖。
