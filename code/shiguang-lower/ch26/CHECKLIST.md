# 第 26 章工程门与手动 UI 清单

> 本会话没有执行环境：以下工程门与手动 UI 均标**待调度方实跑**；勾选前不要写“已通过”。

## 工程门

- [ ] `python -m pip install -r requirements.txt` 后 `python -m pip show streamlit` 显示 `1.68.0`
- [ ] `ruff check .`
- [ ] `ruff format --check .`
- [ ] `python -m compileall -q .`
- [ ] `pytest`（离线；不依赖网络/Ollama/API key；不真实 sleep）
- [ ] README 按命令能跑；`.env.example` 只含占位
- [ ] 仓库无真实密钥；`.env` 未入库
- [ ] `review-record/chl26.md`
- [ ] CI `chl26.yml`
- [ ] 未跑项标“待调度方实跑/未实跑”

## 手动 UI（L1/L2）

- [ ] `python demo_server.py --port 8768 --delay 0.03` 启动；`streamlit run app.py --server.address 127.0.0.1` 启动；记录启动输出
- [ ] 页面标题/图标正确；侧栏显示 base/model/流式/重试；不显示 key
- [ ] 空状态显示 3 个示例问题
- [ ] 发 3 轮：SP001 还在吗 / 能便宜点吗 / 成色怎么样；后两轮仍围绕 SP001
- [ ] assistant 气泡逐字出现；结束后 Markdown 列表/加粗/代码块正常
- [ ] 正常结束后历史增长；最后一条是 assistant；system 仍在首位
- [ ] 点“清空对话”：只剩 system，页面回到空状态
- [ ] 按 F5/新标签页：历史丢失；能解释这是 `session_state` 的内存边界
- [ ] 两个标签页历史互不相通
- [ ] `--fail-mode 401 --fail-times 0`：出现鉴权提示；不重试；不追加假 assistant
- [ ] `--fail-mode 429 --fail-times 0`：出现限流提示；日志有 attempt/retryable
- [ ] `--fail-mode 500 --fail-times 0`：出现服务端错误提示；重试后仍失败
- [ ] `--fail-mode timeout --timeout-delay 3` 且 `SHIGUANG_CHAT_TIMEOUT=1`：出现超时提示；可重试
- [ ] `--fail-mode 429 --fail-times 2`：页面显示“第 1/2 次尝试失败…”，第三次成功
- [ ] `--fail-mode cut --fail-times 0`：持续断流；已到文本上屏 + warning；历史无半句 assistant；输入框禁用
- [ ] 重开 `--fail-mode cut --fail-times 1`：首次断流后点“重试上一条”，复用同一条 user、不新增；重试成功、assistant 入历史
- [ ] `--fail-mode not_sse --fail-times 1`：流式失败后自动整段返回，页面重跑后仍显示“已改用整段返回”
- [ ] 把 base 改成 `.../v1`、timeout 改 0、model 留空：启动即列出问题并停止
- [ ] `SHIGUANG_STREAM=0`：整段返回；首字晚于整段完成；页面重跑后仍显示 usage（教学估算）
- [ ] `SHIGUANG_RETRY_MAX=0` + 429：只请求一次，不等待
- [ ] 日志每行一个 JSON；不含用户原文与 key；断流事件为 `stream_incomplete`
- [ ] `git grep` 无真实密钥；`.env` 未入库
- [ ] （已装 Ollama）切到 Ollama 跑一轮；记录 tag/首次加载/回复风格
- [ ] （未装 Ollama）README/RUNS/review record 三处一致标“未实跑”
- [ ] 页面底部写明 F5/新标签页会丢历史
