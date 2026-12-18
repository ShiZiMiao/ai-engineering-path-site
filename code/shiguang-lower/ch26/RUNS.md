# 第 26 章运行记录

| 日期 | 命令 | 端点/模型 | 读数/结果 | 状态 |
|---|---|---|---|---|
| 2026-12-17 | 正文 CJK 统计 | — | 正文（§1–§8 + 章末块）8,232（其中 §1–§8 7,331、章末块 901；均不含章首/代码块）；章首 502；全文（不含代码块）8,734；含代码 9,027；代码块内 CJK 293 | 已统计（grep 口径） |
| 待跑 | `python demo_server.py --port 8768 --delay 0.03` | 教学回放 8768 | 流式 SSE；非模型 | 待调度方实跑 |
| 待跑 | `streamlit run app.py --server.address 127.0.0.1` | 8501 | 流式/断流/重试/降级 | 待调度方实跑 |
| 待跑 | `pytest` | 离线 | state/config/errors/logging/client/demo server | 已尝试，权限层拒绝 |
| 待跑 | `ruff check .` / `ruff format --check .` / `compileall` | 离线 | — | 已尝试，权限层拒绝 |
| 待跑 | `quarto render`（book） | 全书 | ch26 页面/Mermaid/双主题 | 已尝试，权限层拒绝 |
| — | Ollama 真机 | 第 15 章模型 | — | 未实跑/待读者自测 |
| — | macOS/Linux | — | — | 未验证 |
| — | CI `chl26.yml` | GitHub Actions | — | 未触发 |

## 字数与节长

- 正文（§1–§8 + 章末块）8,232，在 8,000–8,300 内；其中 §1–§8 7,331，章末块 901。
- 章首（H1 + 章首 blockquote + 折叠说明）502；全文（不含代码块）8,734，含代码 9,027；代码块内 CJK 293。
- 口径：`grep -oP '[\x{4e00}-\x{9fff}]' | wc -l`，与第 23–25 章一致；节长为估算，不作验收线。

## 说明

- 本表只记录实际跑过的命令与结果；未跑项保留“待调度方实跑/未实跑/未验证”。
- 本会话尝试 `ruff check`、`python -m compileall`、`pytest`、`quarto render`，均被权限层拒绝；
  上表如实标“已尝试，未跑”，不写成“已验证”。调度方复跑后请补日期与结果。
- `demo_server.py` 的回复是构造示例，不是模型输出；流式不返回 `usage`；
  非流式 `usage` 是教学估算，不是账单。
- 失败注入只用于教学：`--fail-times` 默认 1（第一次失败、之后恢复），0 表示持续失败；
  真实 401 不会自愈。
- 手动 UI 清单见 `CHECKLIST.md`。
- 依赖锁定 `streamlit==1.68.0`（requirements 与 pyproject 一致）；本会话未重装验证，
  调度方实跑时确认 app 冒烟与 `pytest`。
