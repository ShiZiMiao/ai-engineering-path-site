# 第 52 章代码检查清单

> `ruff`/`format`/`compileall`/`pytest` 由调度方本机跑过（2026-12-15，退出码 0，见 `RUNS.md`）；`quarto` 与 CI 未触发。本环境沙箱未放行命令，未复现，不写成“本环境通过”。

## 代码与工程

- [x] `ruff check .` 通过（调度方 2026-12-15，退出码 0）
- [x] `ruff format --check .` 通过（调度方 2026-12-15，退出码 0）
- [x] `python -m compileall -q .` 通过（调度方 2026-12-15，退出码 0）
- [x] `python -m pytest` 通过（调度方 2026-12-15，退出码 0）
- [x] `python main.py all --smoke` 通过（调度方 2026-12-15，退出码 0）
- [x] 全部离线；不下载模型、不联网
- [x] 路径按 `code/shiguang/foundation/ch52/` 为 cwd 可运行
- [x] `README.md` 有 Windows PowerShell 安装与运行命令
- [x] `requirements.txt` / `pyproject.toml` 与代码一致
- [x] 无密钥、无真实 PII、无平台真实数据
- [ ] CI `.github/workflows/ch52.yml` 未触发（只跑离线 smoke 与 pytest）

## 数据与口径

- [ ] 48 题、16/16/16、`Q1601`–`Q1648`、`seed=1601`
- [ ] 题面为 §6.9 去掉日期项、噪声、clip 的教学子集
- [ ] half-up 且无 x.5；答案 30–500
- [ ] `answer_yuan` 是题面公式值，不是市场价
- [ ] 不称测试集/评测集/benchmark；不划 train/test
- [ ] `DATA_CARD.md` 与 `docs/case-shiguang.md` §6.20 一致
- [ ] 不复现 260/280；不用于 P1/P3/P4/客服

## 教学与边界

- [ ] `RuleVerifier` 标 oracle/上界、不可部署
- [ ] `best-of-N = pass@N` 的恒等式条件写清
- [ ] `NoisyVerifier` 标现实玩具、参数示例
- [ ] 所有模拟读数标“构造模拟”，不作真实模型证据
- [ ] L3 真实模型观察只记输出/token/对错，不报准确率
- [ ] 不写模型名、版本、价格、榜单
- [ ] 失败模式至少 3 个；训练只到“一类常见配方”

## 状态与未验证项

- 工程门调度方本机已跑（2026-12-15，退出码 0，见 `RUNS.md`）；本环境未复现。已修 `FURB157`、`UP035` 与 `I001`，并完成第 3–4 轮的 SC 归一化/平票、`--difficulty`、`sweep` 四列、噪声种子、成本单位“元”、数据口径。
- 表 16.2 是解析期望；表 16.4/16.5 已与 `results/sc.csv`、`results/verify.csv` 对齐；全量结果由调度方本机记录，`results/smoke/` 不用于两表。
- 图 16-2 为示意曲线，数据版待 `sweep.csv` 与 `scripts/plot_ch16.py` 生成。
- macOS/Linux 未跑；CI 未触发。
