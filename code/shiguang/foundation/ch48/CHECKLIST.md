# 交付检查清单（CHECKLIST）

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 工程门（ruff/format/compileall/pytest/quarto/CI）**见 RUNS/CI 记录（2026-12-23 核验）**；勾选前先跑命令，未跑项写“未跑”，不把占位写成通过。

## 安装

- [ ] `py -3.12 -m venv .venv`
- [ ] PowerShell 激活 `.\.venv\Scripts\Activate.ps1`（或直接用 `.\.venv\Scripts\python.exe`）
- [ ] `python -m pip install -r requirements.txt`
- [ ] `python -m pip freeze` 的 peft 版本回填 `requirements.txt`/`RUNS.md`
- [ ] 需要 GPU 时按 PyTorch 官方 selector 装 CUDA torch；QLoRA 再装 `requirements-gpu.txt`

## 数据

- [ ] `python main.py prepare --smoke`
- [ ] `data-smoke/summary.json` 的 `raw_items/kept_items/kept_examples` 与预期一致
- [ ] 完整 `python main.py prepare --config configs/sft_small.json`
- [ ] `data/summary.json` 记录 split/task/defect/drop/template 计数
- [ ] 抽查 `train/val/test.jsonl`：字段齐全；前缀正确；无真实 PII
- [ ] 同一 `item_id` 的 4 条任务同 split；test 含见过/未见模板

## 训练

- [ ] `python main.py train --config configs/sft_small.json --smoke`（CPU 20 步）
- [ ] 记录 `runs/smoke/run.json`、`metrics.csv`、`adapter`（val best）、`last`
- [ ] 检查 `run.json` 的 `selected_adapter`/`early_stopped`；早停是否符合 `early_stop_patience`
- [ ] L2：`python main.py train --config configs/sft_small.json --max-steps 200`（GPU 建议）
- [ ] CPU 降级：`--max-steps 100`；只承诺流程/loss/格式改善
- [ ] 记录 model ID/revision/LICENSE、可训练参数、耗时、显存
- [ ] QLoRA（L3）：GPU/WSL/Colab/Linux；Windows 原生未验证则标“未验证”

## 评测

- [ ] `python main.py eval --config configs/sft_small.json --mode base_zero --out-dir runs/sft_small/eval`
- [ ] `python main.py eval --config configs/sft_small.json --mode base_few --out-dir runs/sft_small/eval`
- [ ] `python main.py eval --config configs/sft_small.json --mode lora --adapter runs/sft_small/adapter --out-dir runs/sft_small/eval`
- [ ] `python main.py fixed --config configs/sft_small.json --mode compare --adapter runs/sft_small/adapter`
- [ ] L1：`python main.py fixed --config configs/sft_small.json --mode compare --adapter runs/smoke/adapter`
- [ ] `runs/sft_small/fixed/fixed_compare.jsonl` 有三条 prompt 的 base/adapter 并排输出
- [ ] 三种模式分别落在 `runs/sft_small/eval/<mode>/`，没有互相覆盖
- [ ] `base_few` 用同任务 2 条 train 示例；不是拿前两条凑数
- [ ] 同一 test 只评一次；`eval.json`/`samples.jsonl` 落盘
- [ ] 报告 `template_groups` 的 seen/unseen 两行；`samples.jsonl` 含 `template_group`
- [ ] 报告 per-task n；不设百分比硬线
- [ ] 人工 1–3 分抽 20–30 条；`EVAL.md` 填好
- [ ] 检查 train/test 精确/近重复与模板重叠；seen/unseen 分开报告

## 工程门

- [ ] `ruff check .`
- [ ] `ruff format --check .`
- [ ] `python -m compileall -q .`
- [ ] `python -m pytest`
- [ ] `DATA_CARD.md`/`MODEL_CARD.md`/`RUNS.md`/`EVAL.md` 必填项齐全
- [ ] `MODEL_CARD.md` §1 的 LICENSE 名称/链接/日期已核实；revision 用 `060db...`；未核实不发布
- [ ] `review-record.md` 记录意图、命令、未跑项、风险
- [ ] `.github/workflows/ch48.yml` 绿（CI 只跑小样本/单测，不下载 0.5B）
- [ ] 未提交 `data/`、`runs/`、权重/adapter/大文件

## 发布前

- [ ] 章节文件落地后只加 `book/_quarto.yml` 草稿
- [ ] 审核通过后才加 `_quarto-publish.yml` 与 `code/shiguang/foundation/published.txt`
- [ ] 发布四道门里的 Colab 链接已补；未验证在 review record 标“未通过”
- [ ] 整书 render + Mermaid/SVG 视觉检查
