# A1 运行记录

> 时间线（2026-12-23，Windows，`.venv` Python 3.12，CPU-only；无网络、无 API key）：
> - **第一轮**：调度方实跑 `data` / `eval --split dev` / `eval --split test` / `badcases` / `pytest` / `ruff` / `format` / `compileall`。
> - **第 1 轮审核修改**：改了 `parse.py`、`answer.py`、`pipeline.py`、`badcases.py`、`config.json`、`tests/test_a01.py`；
>   之后由调度方重新生成并回填 `data/kb.jsonl`、`data/rq.jsonl`、`data/summary.json`、`badcases/report.json`
>   （现为 4 例，`earliest_break` 为解析/切分/检索/回答）。
> - **第 2 轮审核修改**：`data.py` 的 `source_ref` 去掉内部编号（改为“商品 SP001”/“退换货规则”），
>   政策 `body` 来源行改为“来源：退换货规则。”，`main.py` 用法/help 与 BC1 模板同步；`kb.jsonl` 已按新口径同步。
> - **第 3 轮审核修改（本轮）**：政策 `body` 文本改动后检索排名有变化，已按当前数据**重跑 `eval --split test`**
>   作为新一轮（RQ0013 的 top-3 由 `["KB0053","KB0049","KB0051"]` 变为 `["KB0053","KB0017","KB0018"]`；
>   汇总仍为 `recall@3=1.0`、`mrr=0.8667`）；`results/test_eval.json` 已更新。
> - **调度方最终复核（2026-12-23 19:35）**：`python main.py data` 正常；`ask "SP004 的成色怎么样？"` 返回 1 句答句 `答：高等数学教材（SP004）的成色为八成新。` 与 1 个引用 `[KB0030#c01]`；`eval --split dev` 为 `0.7 / 0.6667`；`badcases` 输出 BC1–BC4；`results/test_eval.json` 为 `queries=10, top_k=3, recall_at_k=1.0, mrr=0.8667`；`pytest` 7 passed；`ruff check` 通过；`ruff format --check` 15 files；`compileall` 退出码 0；`quarto render book/track-a` 通过（`_book/index.html` 生成）。

## 已跑命令与结果（第一轮，2026-12-23）

| 命令 | 结果 | 备注 |
|---|---|---|
| `python main.py data` | `docs=60`、`queries=30`、`doc_split=train 36/dev 12/test 12`、`query_split=dev 20/test 10`、`doc_type=product 16/policy 4/faq 40`、`gen_seed=3001`、`split_seed=3002` | 与 `data/summary.json` 一致 |
| `python main.py eval --split dev` | `queries=20 top_k=3 recall@3=0.7 mrr=0.6667` | dev 20 条 |
| `python main.py eval --split test` | `queries=10 top_k=3 recall@3=1.0 mrr=0.8667` | **只评一次**，结果在 `results/test_eval.json` |
| `python main.py badcases` | 4 例：BC1 解析 / BC2 切分 / BC3 检索 / BC4 回答 | 报告在 `badcases/report.json` |
| `pytest -q` | `7 passed` | 退出码 0 |
| `ruff check .` / `ruff format --check .` / `python -m compileall -q .` | 通过 / 15 files formatted / 退出码 0 | 第一轮结果 |

## 第 3 轮重跑：`eval --split test`（2026-12-23，新一轮）

- 触发原因：政策 `body` 的来源行去掉内部编号、改为“来源：退换货规则。”后，
  块文本变化导致 RQ0013 的检索排名变化；按“改数据后 test 视为新一轮”的口径重跑一次。
- 结果：`queries=10`、`top_k=3`、`recall@3=1.0`、`mrr=0.8667`；`results/test_eval.json` 已更新；
  RQ0013 的 `top_doc_ids` 现为 `["KB0053","KB0017","KB0018"]`（其余行不变）。
- 之后不再据 test 结果调切分/k；后续若再改数据文本/切分/嵌入，须再次记为新一轮并说明原因。

## 本轮待跑命令（在 `code/shiguang/track-a/a01/`，待调度方实跑）

```powershell
python main.py data
python main.py ask "SP004 的成色怎么样？"
python main.py eval --split dev
python main.py badcases
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

## 待回填 / 核对项

- `eval --split dev`：`recall@3` / `mrr` 是否仍为 0.7 / 0.6667（政策块文本改动后 dev 检索可能变化；以调度方重跑为准并同步正文）。
- `badcases`：4 例 `earliest_break` 为 `解析`/`切分`/`检索`/`回答`；BC1/BC2/BC4 证据锚定实际 top 命中；BC1 `symptom` 不再出现“回答：答：”重复。
- 工程门：`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .` 的退出码与输出。

## test 只评一次记录

- 第一轮：`python main.py eval --split test`；时间：2026-12-23；代码版本：工作区 `code/shiguang/track-a/a01/`（未提交，无 commit hash）；`recall@3=1.0`、`mrr=0.8667`。
- 第 3 轮（新一轮，数据文本改动后）：`python main.py eval --split test`；时间：2026-12-23；
  代码版本：工作区 `code/shiguang/track-a/a01/`（未提交，无 commit hash）；
  输出：`results/test_eval.json`（RQ0013 top-3 更新为 `["KB0053","KB0017","KB0018"]`；汇总 `1.0 / 0.8667`）。
- 后续若再改数据文本/切分/k/嵌入，必须再记为新一轮并说明原因，不覆盖本记录。

## 未验证

- `quarto render`（`book/track-a/` 项目内）与 SVG 浅/深色、Mermaid 浏览器目检待调度方实跑。
- macOS/Linux、远端 CI。
- L3 选做：真实句向量模型/LLM 对照（需要联网/下载/API key，标“未验证”）。
