# 运行记录：第 13 章

> 状态：**已由调度方本机实跑（2026-12-15，CPU）**；下面读数抄自命令输出与 `results/*.csv`。
> 未跑项写“未验证”。

## 1. 环境

- Python 3.12。
- 依赖：`numpy==2.5.5`、`pytest==9.2.0`、`ruff==0.17.1`（见 `requirements.txt`）。
- 无 GPU、无 API key、不联网、不下载模型。
- 平台：写作环境为 Windows；macOS/Linux 未验证。

## 2. 完整 toy 配置（`configs/toy.json`）

| 项 | 值 |
|---|---|
| `gen_seed` / `split_seed` / `train_seed` | 2061 / 2062 / 2063 |
| prompts | 300 |
| label noise | 0.08（只进 train） |
| bandit steps / epsilon / repeats | 200 / 0.1 / 30 |
| reward epochs / lr / l2 | 800 / 0.2 / 0.001 |
| DPO betas / steps / lr | 0.1, 1.0 / 200 / 0.1 |
| hacking N list / stuffed ratio | 1,2,4,8,16,32,64 / 0.5 |

`train_seed` 只用于 bandit/hacking 的运行种子；`train_reward`/`train_dpo` 是全批量确定性训练，不读 seed。

## 3. 命令

```powershell
cd code/shiguang/foundation/ch49
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python main.py preferences
python main.py bandit
python main.py reward
python main.py dpo
python main.py hack
python main.py report
```

CI/快速检查：

```powershell
python main.py preferences --smoke
python main.py bandit --smoke
python main.py reward --smoke
python main.py dpo --smoke
python main.py hack --smoke
python -m pytest
```

## 4. 产物位置

| 命令 | 产物 |
|---|---|
| `preferences` | `data/items.jsonl`、`data/pairs.jsonl`、`data/summary.json` |
| `bandit` | `results/bandit.csv`、`results/bandit_summary.json` |
| `reward` | `runs/reward/model.json`（含 metrics/weights） |
| `dpo` | `runs/dpo/metrics.json` |
| `hack` | `results/hacking.csv` |
| `report` | 只打印产物是否存在 |

## 5. 复跑后要回填

- `preferences`：counts/splits/`noise_flipped_train`（以 `summary.json` 为准）。
- `reward`：train/val/test accuracy、mean margin、权重。
- `dpo`：β=0.1/1.0 的 loss、初始/最终 KL、chosen-rejected margin、初始→最终概率。
- `hack`：N=1…64 的 mean RM score/utility/length/fact rate。
- `bandit`：三种奖励的 most-pulled arm、mean reward、mean regret。
- 耗时：在各命令旁记本机实际耗时；本章目标为秒级，未实测。

## 6. 未验证项

- 2026-12-23 调度方已在本机（Windows 11，CPU）复跑 `pytest` 18 passed、`ruff check`、`ruff format --check`（19 files）、`compileall` 通过；§3 的离线命令已在本机实跑（读数见 §6b），`main.py` 各子命令产物均已生成。
- macOS：CI `macos`（macos-latest，2026-12-23）通过 `pytest`/`ruff`/`compileall`；未做 macOS 桌面/浏览器实测。
- CI：`.github/workflows/ch49.yml` 已存在并在远端运行；本地以工程门为准。
- best-of-N 曲线已生成（图 13.4，`main.py hack` 产出 `results/hacking.csv`）。

## 6b. 本机实测读数（2026-12-15，CPU）

- `bandit`：click → `A-标题党`（奖励 6.8453）、deal → `B-稳成交`（8.6280）、satisfied → `B-稳成交`（9.6433）。
- `reward` 线性权重：bias −0.9452、coverage 2.8526、format 0.3363、claims 1.4263、bullets −1.0986。
- `dpo`：beta 1.00 时 p3 从 0.2612 升到 0.7716；beta 0.10 时只到 0.4044。
- `hack`：N=1 → RM 2.4858、utility 3.5533、fact 1.0000；N=64 → RM 4.4554、utility 1.5880、fact 0.0000。
- `pytest`：18 passed。

## 7. 复现口径

同一份代码、`configs/toy.json`、三个 seed、同一依赖版本，应得到同一份 `summary.json` 与同一组 toy 读数。若不同，先查 Python/NumPy 版本、脚本目录（`main.py` 用脚本所在目录定位数据）和是否改了 config。
