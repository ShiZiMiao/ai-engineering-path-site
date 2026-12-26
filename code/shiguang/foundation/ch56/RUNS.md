# RUNS：第 56 章 P3

> 运行记录。数据/结果已由调度方复跑回填（2026-12-15）；工程门已于 2026-12-23 本地实测通过（`pytest` 13 passed、`ruff check`、`ruff format --check`、`compileall`、`quarto render`、CI）；3-seed 与 seller CI/一致性已于 2026-12-23 补齐。

## 环境

- 目标：Windows 优先，Python 3.12，CPU-only，离线；`requirements.txt` 锁版本；`configs/p3.json` 由 `config.py` 在导入时读取。
- macOS/Linux 未验证。

## 命令与预期输出（形状）

```powershell
python main.py data
# items=120 images=300 text_items=40
# train: items=72 images=180 text_items=24
# val: items=24 images=60 text_items=8
# test: items=24 images=60 text_items=8
```

```powershell
python main.py annotate
# disputes=... rate=... hours=...
# category: raw=... kappa=... n=300
# color: raw=... kappa=... n=300
# condition: raw=... kappa=... n=300
# text: raw=... kappa=... n=100
```

```powershell
python main.py train
# seed=2004 best_val=...
python main.py train --seeds 2004,2005,2006
# seed=2004 best_val=...
# seed=2005 ...
# seed=2006 ...
```

```powershell
python main.py eval
# test_joint=... ci=[..., ...]
# per_dim={...}
```

```powershell
python main.py ocr
# ocr n_test=20 exact=... char_acc=...
```

```powershell
python main.py compare
# seller 手填（构造基线）: joint=... text=None
# CNN 自训: joint=... text=None
# OCR + 规则: joint=None text=...
# CNN + OCR: joint=... text=...
# VLM: joint=None text=None
```

```powershell
python main.py prefill
# chosen=... val={'coverage': ..., 'error': ..., 'accepted': ...}
```

```powershell
python main.py curve
# CURVE items=18 images=... val_joint=...
# CURVE items=36 ...
# CURVE items=54 ...
# CURVE items=72 ...
```

```powershell
python main.py cost
# annotation_hours=... cnn_s_per_1000=...
```

```powershell
python main.py all --smoke
# SMOKE ok
```

## 回填状态

- `results/summary.json`：数据计数（`data/summary.json` 的副本；已知 300/120/72-24-24/180-60-60/40/100）；已回填。
- `results/agreement.json`：逐维 raw agreement/kappa、争议率、gold vs truth；已回填。
- `results/train.json`：seed 2004/2005/2006 的 val 联合 exact 0.5500 / 0.6000 / 0.6667（范围 0.5500–0.6667），train_seconds 分别 12.01/9.60/9.17s；test 不在这里。
- `results/eval.json`：test 只评一次；逐维/联合/区间/切片/item 一致性；已回填。
- `results/ocr.json`：文字子集 test exact 0.4；`by_blur` 已按 0/1/2 回填。
- `results/seller.json`：手填基线；joint 0.5000、joint_ci [0.3773, 0.6227]、per_dim category 0.8667/color 0.9167/condition 0.6500、text exact 0.5000（n=20）、item 一致性 24/24=1.0000；已由 `python main.py seller` 单跑回填。
- `results/routes.json` / `results/compare.csv`：路线对比（三维/四维口径分列）；已回填。
- `results/curve.csv`：18/36/54/72 train item 的 **val** 数据效率；已回填（54→72 回落）。
- `results/prefill.json`：val 阈值 0.65、覆盖率/错误率；已回填。
- `results/cost.json`：标注人时 7.52h、训练 0.19min、推理 1.24/0.84/2.08 秒/千张、人工确认场景；已回填。

## 3 seed 与 seller 复跑（2026-12-23，Windows 11，CPU）

- `python main.py train --seeds 2004,2005,2006`：seed=2004 0.5500、seed=2005 0.6000、seed=2006 0.6667；范围 0.5500–0.6667；`results/train.json` 已写 `seeds=[2004,2005,2006]`。
- `python main.py seller`：joint=0.5000，joint_ci=[0.3773, 0.6227]，per_dim category 0.8667 / color 0.9167 / condition 0.6500，text exact 0.5000（n=20），item consistency 24/24=1.0000；`results/seller.json` 已回填。

## 说明

- 标注人时是“按假设秒数估算”，不是实测工时；训练分钟/推理秒/千张是本机实测；VLM token 是估算。
- 60 图/24 item 不报显著性；3 个 train seed 报 per-seed val + 范围；test 只由 `eval` 评一次。
- 任何未跑项在正文与 review record 标“未验证”。
- macOS 未验证（无 macOS 环境）；Windows 已实测；Linux 经 `ch56.yml` CI 测试。

## 工程门实跑（2026-12-23，Windows 11，CPU）

- `pytest`：13 passed in 3.00s。
- `ruff check .`：All checks passed；`ruff format --check .`：24 files already formatted；`python -m compileall -q .`：exit 0。
- `quarto render book`：本地通过；CI `ch56` 已有 workflow。
