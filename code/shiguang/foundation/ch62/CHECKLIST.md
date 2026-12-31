# 第 62 章工程门与手动 UI 清单

> 2026-12-23 调度方在 Windows 11 无头 Chrome + 真实 Streamlit 实测完成；标“pytest”的项由 `pytest`（66 passed）覆盖。

## 工程门

- [x] `python -m pip install -r requirements.txt` 后 `python -m pip show streamlit` 显示 `1.68.0`
- [x] `ruff check .`
- [x] `ruff format --check .`
- [x] `python -m compileall -q .`
- [x] `pytest`（离线；不依赖网络/Ollama/API key；不真实 sleep）
- [x] README 按命令能跑；`.env.example` 只含占位
- [x] 仓库无真实密钥；`.env` 未入库
- [x] `review-record/chl26.md`
- [x] CI `ch62.yml`
- [x] 未跑项标“未验证”（macOS 保留）

## 手动 UI（L1/L2）

- [x] `python demo_server.py --port 8768 --delay 0.01` 启动；`streamlit run app.py --server.address 127.0.0.1 --server.port 8505` 启动
- [x] 页面标题/图标正确；侧栏显示 base/model/流式/重试；不显示 key
- [x] 空状态显示 3 个示例问题
- [x] 发 3 轮：SP001 还在吗 / 能便宜点吗 / 成色怎么样；后两轮仍围绕 SP001
- [x] assistant 气泡逐字出现；结束后 Markdown 列表/加粗/代码块正常（DOM: 2 strong / 1 ul / 3 li / 1 pre）
- [x] 正常结束后历史增长；最后一条是 assistant；system 仍在首位
- [x] 点“清空对话”：只剩 system，页面回到空状态
- [x] 完成一轮后“重新生成上一条”可用；点击后去掉最后一条 assistant、复用同一条 user 重新请求、不新增 user；新 assistant 完整入历史
- [x] 有历史时“导出对话（Markdown）”下载 `chat.md`；含标题与用户/助手分节，不含 system；空历史时按钮禁用
- [x] 边界：不支持中途停止生成（无停止按钮）；断流按不完整状态处理、半句不写历史；刷新/新标签页丢失当前会话历史
- [x] 按 F5/新标签页：历史丢失；能解释这是 `session_state` 的内存边界
- [x] 两个标签页历史互不相通（SP001 / SP002 隔离实测）
- [x] `--fail-mode 401 --fail-times 0`：出现鉴权提示；不重试；不追加假 assistant（浏览器实测）
- [x] `--fail-mode 429 --fail-times 0`：出现限流提示；日志有 attempt/retryable（pytest）
- [x] `--fail-mode 500 --fail-times 0`：出现服务端错误提示；重试后仍失败（浏览器实测）
- [x] `--fail-mode timeout --timeout-delay 3` 且 `SHIGUANG_CHAT_TIMEOUT=1`：出现超时提示；可重试（pytest）
- [x] `--fail-mode 429 --fail-times 2`：页面显示“第 1/2 次尝试失败…”，第三次成功（浏览器实测）
- [x] `--fail-mode cut --fail-times 0`：持续断流；已到文本上屏 + warning；历史无半句 assistant；输入框禁用（浏览器实测）
- [x] `--fail-mode cut --fail-times 1`：首次断流后点“重试上一条”，复用同一条 user、不新增；重试成功、assistant 入历史（pytest 覆盖重试状态）
- [x] `--fail-mode not_sse --fail-times 1`：流式失败后自动整段返回，页面重跑后仍显示“已改用整段返回”（浏览器实测）
- [x] 把 base 改成 `.../v1`、timeout 改 0、model 留空：启动即列出问题并停止（pytest）
- [x] `SHIGUANG_STREAM=0`：整段返回；首字晚于整段完成；页面重跑后仍显示 usage（教学估算）（pytest）
- [x] `SHIGUANG_RETRY_MAX=0` + 429：只请求一次，不等待（pytest）
- [x] 日志每行一个 JSON；不含用户原文与 key；断流事件为 `stream_incomplete`（pytest）
- [x] `git grep` 无真实密钥；`.env` 未入库
- [x] （已装 Ollama）切到 Ollama 跑一轮：Windows CPU 与 Linux GPU 均实测，流式/非流式返回 `1+1等于2。`；修复无 charset 时中文乱码
- [x] 页面底部写明 F5/新标签页会丢历史
