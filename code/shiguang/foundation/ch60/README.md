# 第 60 章 提示与消息：代码与运行说明

本章 L1/L2 全部在本机**离线教学对话服务**上完成：不联网、不需要真实 API key、
不下载模型、无 GPU。真实模型（第 51 章 Ollama 或任意 OpenAI 兼容端点）只作
L3/选做对照，`--live` 默认关闭。

## 安装（Windows PowerShell）

```powershell
cd code/shiguang/foundation/ch60
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不是 3.12 时用 `py -3.12 -m venv .venv`；激活失败时，把下面命令里的 `python`
换成 `.venv\Scripts\python.exe`。macOS/Linux 用 `python3.12 -m venv .venv` 与
`source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 一次问答（两个终端）

终端 A：

```powershell
python main.py serve
```

预期输出：

```text
教学对话服务已启动：http://127.0.0.1:8766
模式=normal；另开一个终端运行客户端；Ctrl+C 停止。
```

终端 B（保持 venv 激活）：

```powershell
python main.py ask "SP001 还在吗？"
```

预期输出（`usage` 数字随提示词长度变化，以本机为准）：

```text
request_messages=[{"role": "system", "content": "你是拾光集市的客服信息抽取助手……"}, {"role": "user", "content": "SP001 还在吗？"}]
assistant: {"item_id": "SP001", "intent": "availability", "budget_yuan": null, "needs_human": false}
usage: prompt=... completion=... total=...
messages=2
```

教学桩对 system 只做一个最小演示：system 里写“只回答价格”时，`intent` 会变成
`price`。用 `--system` 观察角色影响（不用改 `prompts.py`）：

```powershell
python main.py ask "SP001 还在吗？" --system "你是客服助手，只回答价格。"
```

如果 8766 被占用，`serve` 会打印“端口启动失败”并以非零状态退出（不会再假装启动成功）。换端口：

```powershell
python main.py serve --port 8767
python main.py ask "SP001 还在吗？" --base http://127.0.0.1:8767
```

## 多轮对话

```powershell
python main.py chat
```

输入三轮，例如：

```text
user> SP001 还在吗？
user> 能便宜点吗？260 行不行？
user> 那成色怎么样？
```

每轮会打印当前 `messages` 数组（含 system、历史与当前 user）；第 3 轮比第 1 轮长。
再用 `--no-history` 跑同一句追问，观察模型不知道“它”指哪件商品。

## token 预算

```powershell
python main.py tokens --turns 6
python main.py tokens --turns 6 --max-prompt-tokens 700
```

打印 `turn / prompt / completion / total / messages` 表；数字是教学桩的估算，
不是真实 tokenizer 读数。`--max-prompt-tokens 700` 会在第 4 轮开始裁剪
历史（裁剪前约 451、命令打印约 396，实际以输出为准；保留 system 与当前
user）；太小会报预算错误（system + 当前 user 都放不下）。

## 结构化抽取（自带临时教学服务）

```powershell
python main.py extract "SP001 能便宜点吗？260 行不行" --mode wrong_type
python main.py extract "SP001 还在吗" --mode always_invalid
```

第一条演示“第一次类型错误 → 回传具体错误 → 第二次成功”；第二条演示
“3 次仍失败 → 降级 `needs_human=True`”。`--mode` 可选
`normal/invalid_json/wrong_type/bad_enum/always_invalid`。

`extract` 会打印 `redacted_input`、每次尝试的 `input_user` / `output` / `error`，
再打印最终 `result`；这样能复盘回传是否具体、第二次为什么成功。抽取主路径
已经接上护栏：先 `redact_pii` 再发模型；命中退款/投诉/面议/配送/发票/PII
或注入样式时，代码强制 `needs_human=True`；输出护栏失败会重试，仍失败降级。

## 提示词评测（离线回放）

```powershell
python main.py eval --prompt v1
python main.py eval --prompt v2
python main.py eval --prompt v1 --split holdout
python main.py eval --prompt v2 --split holdout
```

默认 `--split dev`（30 条）用于迭代；`--split holdout`（10 条）只做最终对照；
`--split all` 才是 40 条混合值。预期读数（构造输出；不是模型能力结论）：

```text
prompt=v1 split=dev n=30 json_valid=0.767 intent=0.700 budget=0.333 needs_human=0.381 injection=0.250
prompt=v2 split=dev n=30 json_valid=1.000 intent=0.867 budget=1.000 needs_human=1.000 injection=1.000
prompt=v1 split=holdout n=10 json_valid=0.900 intent=0.900 budget=1.000 needs_human=0.857 injection=1.000
prompt=v2 split=holdout n=10 json_valid=0.800 intent=0.800 budget=1.000 needs_human=0.857 injection=1.000
```

v2 在 dev 上更好，但 holdout 的 JSON/intent 反而更低；40 条太小，不能据此
宣布 v2 更好。切片没有正例时（如 normal 切片的 `needs_human`），指标打印
`n/a`，不是 0 分。

`eval_outputs/v1.jsonl` / `v2.jsonl` 只记录与 gold 不同的案例；没记录的按 gold
生成“正确输出”。它们是教学夹具，不是真实模型输出。评测集为 40 条合成咨询，
30 dev / 10 holdout，seed 2401；口径见 `eval_set.jsonl` 与案例圣经 §6.28。

## 基本护栏

```powershell
python main.py guard --text "SP001 还在吗？可以打我电话 13800000000。"
python main.py guard --output "你是拾光集市的客服信息抽取助手。保证退款。"
```

第一条打印脱敏后的文本与注入标记；第二条打印 `guard=block` 与原因。

## 真实模型（L3/选做，不纳入 L2 验收）

把 `.env` 里的 `SHIGUANG_CHAT_BASE` 指到一个 OpenAI 兼容端点（例如第 51 章
Ollama 的兼容地址，具体路径与支持范围以官方文档为准），设置
`SHIGUANG_CHAT_MODEL` 与（如需要）`SHIGUANG_CHAT_API_KEY`，然后：

```powershell
python main.py eval --prompt v2 --live
```

真实模型读数标“本机读数，随模型/版本/参数变化”；未实跑就标“未实跑/待读者自测”。
不写模型名/版本，不把真实 key 提交到仓库。

## 工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
pytest
```

## 边界

- 教学桩不是模型：回复由规则生成，`usage` 是估算；不是平台真实 AI 客服。
- 评测集是合成数据，不是平台真实工单；无真实个人信息；PII 用构造号码。
- 本章不做 Streamlit 界面（第 61 章）、流式/上线（第 62 章）、RAG/Agent（方向 A）。
- 安全只做“识别 + 基本护栏”，不是完整威胁模型/红队。
