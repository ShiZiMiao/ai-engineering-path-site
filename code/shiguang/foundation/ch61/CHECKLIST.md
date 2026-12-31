# 第 61 章工程门与手动 UI 清单

## 工程门

- [x] `python -m pip install -r requirements.txt` 后 `python -m pip show streamlit` 显示 `1.68.0`
- [x] `ruff check .`
- [x] `ruff format --check .`
- [x] `python -m compileall -q .`
- [x] `pytest`（离线；不依赖网络/Ollama/API key；不真实 sleep）
- [x] README 按命令能跑；`.env.example` 只含占位
- [x] 仓库无真实密钥；`.env` 未入库
- [x] `review-record/chl25.md`
- [x] CI `ch61.yml`
- [x] 未跑项标“未验证”（macOS 保留）

## 手动 UI（L1/L2）

- [x] `python demo_server.py --port 8767` 启动；`streamlit run app.py --server.address 127.0.0.1` 启动
- [x] 页面标题/图标正确；侧栏显示 base/model；不显示 key
- [x] 空状态显示 3 个示例问题
- [x] 发 3 轮：SP001 还在吗 / 能便宜点吗 / 成色怎么样；后两轮仍围绕 SP001
- [x] 首轮提交后空状态消失，只剩新气泡（不与空状态同时出现）
- [x] 每轮 assistant 气泡渲染 Markdown 列表/加粗/代码块
- [x] `len(st.session_state.messages)` 随轮次增长；system 仍在首位
- [x] 发“我的个人信息会被保存吗？”：转人工话术，不返回商品信息
- [x] 点“清空对话”：只剩 system，页面回到空状态
- [x] 按 F5/新标签页：历史丢失；能解释这是 `session_state` 的内存边界
- [x] 两个标签页历史互不相通
- [x] 改 `.env` base/model 后按 README 完整命令重启页面；`app.py` 不改（`.env.example` 完整、config 单测覆盖 `.env` 读取）
- [x] （已装 Ollama）切到 Ollama 跑一轮：`chat_client.chat` 返回 `1+1等于2。`（Windows CPU Ollama 0.40.25）
- [x] 页面底部写明 F5/新标签页会丢历史
- [x] 停掉 demo_server 再发一条：出现 `st.error`、不追加假 assistant；重启 demo_server 后清空再继续，不出现重复 assistant（浏览器实测，`scripts/ch61_error_state_e2e.py`）
