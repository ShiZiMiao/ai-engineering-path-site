# 第 25 章工程门与手动 UI 清单

## 工程门

- [ ] `python -m pip install -r requirements.txt` 后 `python -m pip show streamlit` 显示 `1.68.0`
- [ ] `ruff check .`
- [ ] `ruff format --check .`
- [ ] `python -m compileall -q .`
- [ ] `pytest`（离线；不依赖网络/Ollama/API key）
- [ ] README 按命令能跑；`.env.example` 只含占位
- [ ] 仓库无真实密钥；`.env` 未入库
- [ ] `review-record/chl25.md`
- [ ] CI `chl25.yml`
- [ ] 未跑项标“待调度方实跑/未实跑”

## 手动 UI（L1/L2）

- [ ] `python demo_server.py --port 8767` 启动；`streamlit run app.py --server.address 127.0.0.1` 启动；记录启动输出
- [ ] 页面标题/图标正确；侧栏显示 base/model；不显示 key
- [ ] 空状态显示 3 个示例问题
- [ ] 发 3 轮：SP001 还在吗 / 能便宜点吗 / 成色怎么样；后两轮仍围绕 SP001
- [ ] 首轮提交后空状态消失，只剩新气泡（不与空状态同时出现）
- [ ] 每轮 assistant 气泡渲染 Markdown 列表/加粗/代码块；页面滚动正常
- [ ] `len(st.session_state.messages)` 随轮次增长；system 仍在首位
- [ ] 发“我的个人信息会被保存吗？”：转人工话术，不返回商品信息
- [ ] 点“清空对话”：只剩 system，页面回到空状态
- [ ] 按 F5/新标签页：历史丢失；能解释这是 `session_state` 的内存边界
- [ ] 两个标签页历史互不相通
- [ ] 停掉 demo_server 再发一条：出现 `st.error`，不追加假 assistant
- [ ] 重启 demo_server，先清空再继续，不出现重复 assistant
- [ ] 改 `.env` base/model，按 README 的完整命令重启页面；`app.py` 不改
- [ ] （已装 Ollama）切到 Ollama 跑一轮；记录 tag/首次加载/回复风格
- [ ] （未装 Ollama）README/RUNS/review record 三处一致标“未实跑”
- [ ] 页面底部写明 F5/新标签页会丢历史
