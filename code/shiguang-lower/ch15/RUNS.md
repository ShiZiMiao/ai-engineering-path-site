# 第 15 章运行记录

> 状态：**batch/quant 已出本机确定性模拟值；其余待复跑/待回填**。本写作环境未执行任何 Python/pytest/ruff 命令，也未安装 Ollama；这里只登记要跑什么、记录什么，不把计划写成结果。

## 1. 计划与状态

| run_id | 命令 | 关键 seed | 状态 | 备注 |
|---|---|---|---|---|
| 15-kv-01 | `python main.py kv --lengths 64,128,256,512` | 1503 | 待复跑 | 读每步位置数、累计投影、墙钟；验证 `cache 前后输出一致: True` |
| 15-batch-01 | `python main.py batch --requests 120 --rate 3.0 --batch-sizes 1,2,4,8` | 1502 | 已出数（环境/退出码待回填） | 本机确定性模拟（表 15.3）；换参数/实现会变 |
| 15-quant-01 | `python main.py quant --bits 8,4 --size 256` | 1504 | 已出数（环境/退出码待回填） | 本机确定性模拟（表 15.4）；换参数/实现会变 |
| 15-cost-01 | `python main.py cost --example` | — | 待复跑 | 示例参数含 prefill；算出的账不是报价 |
| 15-ask-01 | `python main.py ask --prompt "..." --temperature 0 --max-tokens 64 --seed 42` | 42 | 待复跑 | 需 Ollama；记录模型 tag 与 digest |
| 15-bench-01 | `python main.py bench --repeats 5` | 42 | 待复跑 | 需 Ollama；40 次请求；结果写 `results/bench.jsonl` |
| 15-test-01 | `python -m pytest` | — | 待复跑 | 离线测试 |
| 15-lint-01 | `ruff check .`；`ruff format --check .`；`python -m compileall -q .` | — | 待复跑 | 工程门 |

## 2. 真机记录（每条 bench 另填一张）

| run_id | Ollama 版本 | 模型 tag + digest | 量化标签 | 硬件（CPU/内存/系统） | 退出码 | 备注 |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |

## 3. 发布前待办

1. 在本机装 Ollama，跑通 `ollama run` 与 `python main.py bench`；回填上表。
2. 核对模型 tag 存在、digest、文件大小与许可证（以官方模型页为准）；正文只写示例 tag，不写具体许可证名。
3. 核对 Windows 安装路径与 `ollama --version` 的实际输出；macOS/Linux 未验证，保留说明。
4. 跑 `quarto render`，检查 Mermaid 与 SVG 在浅/深两套主题下的显示。
5. 把 review record 的 G2/G6 从“未验证”改成“实跑日期 + 环境 + 退出码”，并同步正文表 15.3/15.4/15.6 的读数。
