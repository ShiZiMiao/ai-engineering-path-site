# 第 24 章运行记录

| 日期 | 命令 | 端点/模型 | 提示词/切分 | 读数 | 状态 |
|---|---|---|---|---|---|
| 2026-12-17 | `python main.py eval --prompt v1` | 离线回放（构造输出） | v1 / dev | json_valid=0.767 intent=0.700 budget=0.333 needs_human=0.381 injection=0.250 | 设计值；待本机复跑 |
| 2026-12-17 | `python main.py eval --prompt v2` | 离线回放（构造输出） | v2 / dev | json_valid=1.000 intent=0.867 budget=1.000 needs_human=1.000 injection=1.000 | 设计值；待本机复跑 |
| 2026-12-17 | `python main.py eval --prompt v1 --split holdout` | 离线回放（构造输出） | v1 / holdout | json_valid=0.900 intent=0.900 budget=1.000 needs_human=0.857 injection=1.000 | 设计值；待本机复跑 |
| 2026-12-17 | `python main.py eval --prompt v2 --split holdout` | 离线回放（构造输出） | v2 / holdout | json_valid=0.800 intent=0.800 budget=1.000 needs_human=0.857 injection=1.000 | 设计值；待本机复跑 |
| — | `python main.py eval --prompt v2 --live` | 真实端点（未配置） | v2 / dev | — | 未实跑/待读者自测 |
| — | `pytest` | 离线 | — | — | 待调度方实跑 |
| — | `ruff check .` / `ruff format --check .` / `compileall` | 离线 | — | — | 待调度方实跑 |

说明：前四行是构造输出回放的**设计读数**，用来让正文表 24.4、测试断言与 README
一致；不是真实模型能力结论。holdout 只做最终对照；v2 在 dev 上更好，但 holdout
的 JSON/intent 反而更低，40 条不足以宣布 v2 更好。真实模型读数必须由读者在
自己的模型/端点上跑 `--live`，并标“本机读数，随模型/版本/参数变化”。
