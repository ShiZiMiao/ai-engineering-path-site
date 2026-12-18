# 第 17 章代码检查清单（CHECKLIST）

## G1 结构

- [x] `data.py` 生成 400/100/4；4 品类各 25 族；80 主 + 20 配件；20 组易混对。
- [x] 按族 60/20/20 = 240/80/80；易混对同侧；item 级切分只用于泄漏对照。
- [x] `README` 的路径、命令、seed 与 `CONTRAST.md`/`DATA_CARD.md` 一致。
- [x] 代码目录只用 `ch17`，不写其他章。

## G2 代码

- [x] `python main.py data` 输出计数与 `summary.json` 一致。
- [x] `python main.py demo` 形状/范数正确（调度方实跑）。
- [x] `python main.py toy` loss 有限，相似度矩阵形状 6×6（调度方实跑）。
- [x] `python main.py train --smoke` 跑通；loss 有限；不评估 test（本机实跑）。
- [x] `python main.py eval --smoke`：test 指标在 [0,1]（本机实跑，errors=62）。
- [x] `python main.py eval` 写出 `eval.json` 与 `errors.csv`（调度方实跑）。
- [x] `python main.py leak --epochs 10` 已重写为同池对照并复跑：family 0.2250 / item 0.2625。（本机实跑，2026-12-15）
- [x] `pytest` 18 passed；`ruff check` All checks passed；`ruff format --check` 24 files；`compileall` rc=0（本机实跑）。
- [x] 工程门已由调度方实跑并签日期（2026-12-15）。
- [x] 未跑项（L3 预训练、渲染视觉门）在 `RUNS.md` 标未验证。

## G3 事实

- [ ] 论文元数据（8 篇）在线核对（正文 §7 已列标题/作者/年份/arXiv，待核对）。
- [x] 随机解析基线 R@1=3/79、R@5=1−C(76,5)/C(79,5)、MRR=0.1345 与代码/结果一致。
- [x] 400/100/240/80/80/360/80/79 的计数与 `summary.json` 一致。
- [ ] 不写模型名/版本/榜单/价格；L3 model ID/revision 只在 README/CONTRAST。

## G4 教学

- [ ] 概念簇 ≤3；L1→L2→L3；无“显然/易得/众所周知”。
- [ ] 每节有“本节目标”和“带走一句话”。
- [ ] 必做/选做/挑战分开；答案不抢在问题前。
- [ ] 族命中 Recall@k 与标准 IR recall 的区别写清。

## G5 一致

- [ ] `listing_id`/`family_id`/`title`/`desc`/`category`/`condition`/`is_accessory`/`confusable_with` 与 §6.21 一致。
- [ ] 四个 seed 名称/值三处一致。
- [ ] “相似≠可替代”只作回链，不改 §5.2。
- [ ] 不写 P1 已上线/平台规模/成交数据。

## G6 工程

- [ ] `requirements.txt` 只有 torch/pytest/ruff；L3 另列 `requirements-l3.txt`。
- [ ] README 有 PowerShell 安装/运行命令、CPU 时间/内存、未验证项。
- [ ] `CONTRAST.md`/`DATA_CARD.md`/`RUNS.md`/`review-record.md` 齐全。
- [ ] CI `.github/workflows/chl17.yml` 只跑 ruff/format/compileall/pytest。
- [ ] 不存密钥、不写 PII、不联网跑测试。

## G7 时效/算力

- [ ] 原理层/方法层/工具层标注；不写死版本/价格/排名。
- [ ] L1/L2 CPU-only、离线；L3 需联网，标未验证。
- [ ] 精确检索成本算例标假设。

## G8 AI 审查

- [ ] `review-record.md` 记录 AI 生成/审查、未跑项。
- [x] 不伪造读数；表 17.4 已有调度方实跑读数，未跑项标“未验证”。
- [ ] 代码与正文的边界一致：不写 ANN/向量库/混合/rerank；不写 RAG/CLIP 实现。
