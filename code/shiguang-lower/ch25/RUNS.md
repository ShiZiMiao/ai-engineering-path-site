# 第 25 章运行记录

| 日期 | 命令 | 端点/模型 | 读数/结果 | 状态 |
|---|---|---|---|---|
| 2026-12-17 | 正文 CJK 统计 | — | 主编口径 8,312 → 删减 38 字（约 8,274）；本仓 CJK 口径 7,908（§1–§8，不含章末块）；章末块 1,226；全文 9,134；§5 1,350 | 已统计（grep 口径） |
| 待跑 | `python demo_server.py --port 8767` | 教学回放 8767 | 预置回复；非模型 | 待调度方实跑 |
| 待跑 | `streamlit run app.py --server.address 127.0.0.1` | 8501 | 3 轮/Markdown/清空/F5 边界 | 待调度方实跑 |
| 待跑 | `pytest` | 离线 | state/config/client/demo server | 权限层拒绝，未跑 |
| 待跑 | `ruff check .` / `ruff format --check .` / `compileall` | 离线 | — | 权限层拒绝，未跑 |
| 待跑 | `quarto render`（book） | 全书 | ch25 页面/Mermaid/双主题 | 权限层拒绝，未跑 |
| — | Ollama 真机 | 第 15 章模型 | — | 未实跑/待读者自测 |
| — | macOS/Linux | — | — | 未验证 |
| — | CI `chl25.yml` | GitHub Actions | — | 未触发 |

## 字数与节长

- 主编口径 8,312 → 删减 38 字（约 8,274）；本仓 CJK 口径 7,908（§1–§8，不含章末块），在 7,900–8,300 内。
- §5 1,350 字，未到 1,500；无需额外记录。
- 章末“本章练习与验收”1,226 字；全文 9,134 字。
- 口径：`grep -oP '[\x{4e00}-\x{9fff}]' | wc -l`，与第 23/24 章一致。

## 说明

- 本表只记录实际跑过的命令与结果；未跑项保留“待调度方实跑/未实跑/未验证”。
- `demo_server.py` 的 `usage` 是教学估算（CJK 1 token、其他约 4 字符 1 token），
  不是账单；Ollama 读数随模型/版本/硬件变化，不写模型排名。
- 手动 UI 清单见 `CHECKLIST.md`。
- 依赖锁定 `streamlit==1.68.0`（requirements 与 pyproject 一致）；本会话未重装验证，
  调度方实跑时确认 app 冒烟与 pytest。
- 第 2–5 轮：demo_server 改为多轮历史解析商品编号，敏感词补个人信息/隐私/身份证，
  SP001 回复加 Markdown 加粗/围栏代码块；启动/重启命令统一 `--server.address 127.0.0.1`；
  state 拒绝空串；app 首轮不再叠画空状态；对应测试已补，待调度方实跑。
- 本次会话的 Python/ruff/pytest/quarto 执行被权限层拒绝；上表如实标“未跑”，
  不写成“已验证”。调度方复跑后请补日期与结果。
