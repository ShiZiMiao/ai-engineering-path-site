# 第 5 章代码审查记录（正则化、优化器与泛化）

> 结论：**主编审核与读者试读通过，内容冻结**。主编/试读复核 `ruff`/
> `format` 通过、`pytest` 33 passed、8 skipped、`smoke` PASS；正文读数已
> 回填。本会话未执行 `ruff`/`compileall`/Quarto；图 5.3 的 SVG 标题已手动
> 修正，`make_figures.py` 未重跑。

## 意图

用小样本 + 标签噪声的合成二分类、可换归一化/激活/Dropout 的小 MLP，
把“train 降、val 不降”之后的训练配方拆成可对比的因素：weight decay、
Dropout、early stopping、BN/LN/RMSNorm、激活、SGD/momentum/Adam/AdamW、
warmup/cosine、梯度裁剪与消融。主线 CPU-only；不写模型能力结论。

## 改动

- 新增 `code/shiguang/foundation/ch41/`：
  - `data.py`：小样本合成数据、标签翻转、分层切分、train 统计量标准化。
  - `model.py`：`RecipeMLP`，可换 norm/activation/dropout。
  - `norm.py`：手写 LayerNorm/RMSNorm，与 PyTorch 对照。
  - `optim.py`：参数组、四种优化器、三种调度。
  - `train.py`：`TrainConfig`、五步循环、早停/restore、裁剪、train/val/gap 历史。
  - `ablation.py`：8 配置 × 多 seed、mean/std、CSV。
  - `main.py`：`baseline`/`regularize`/`norm`/`activation`/`optimizer`/
    `schedule`/`clip`/`ablation`/`smoke`。
  - `practice.py`：必做 TODO 1–6 + L3 TODO 7–8。
  - `tests/`：数据、模型、归一化、优化器、训练、消融、练习 skip。
  - `make_figures.py`：图 5.1–5.3 的 light/dark SVG 生成器。
  - `README.md`、`DATA_NOTES.md`、`CHECKLIST.md`、`requirements.txt`、
    `pyproject.toml`、`.gitignore`。
- 新增正文 `book/foundation-lower/05-regularization-optimizers.qmd`。
- `book/assets/images/chl05/` 下三组 6 个 SVG；图 5.3 标题已手动修正，`make_figures.py` 未在本会话重跑。
- 同步 `book/_quarto.yml`、`DEPENDENCIES.md`、`GLOSSARY.md`、`STYLE.md`；
  `_quarto-publish.yml`、`code/shiguang/foundation/published.txt` 未改。
- 跨章修订：`book/foundation-lower/02-pytorch-basics.qmd:273` 的模块守卫句
  按裁决替换；本记录第 6 节登记。

## 我跑了什么

- **写作会话未执行 Python、pytest、ruff、Quarto 或 CI**（沙箱限制）；下列
  运行结果来自主编/试读复核。
- 主编复核：`ruff check`/`ruff format --check` 通过；`pytest` 33 passed、
  8 skipped；`smoke` PASS；`baseline`/`regularize`/`norm`/`optimizer`/
  `schedule`/`clip`/`ablation` 有本机读数（见 `DATA_NOTES.md`）。
- 静态核对：
  - 代码目录只在 `code/shiguang/foundation/ch41/`；未写到别的册。
  - `model.py` 块顺序 Linear → Norm → Activation → Dropout。
  - `optim.py` 的 param groups 排除 bias/norm；AdamW 与 Adam 分开。
  - `train.py` 早停只监控 val；restore 用 `copy.deepcopy(state_dict)`。
  - `ablation.py` 固定 `data_seed`/`split_seed`，只改一个因素。
  - 正文读数已用本机复跑回填；没有编造数字。

## 未验证

- `python -m compileall -q` 未单独复核。
- `make_figures.py` 未在本会话重跑；图 5.3 SVG 是手动修正标题的版本。
- Mermaid 图 5.4 未渲染；未查 `mermaid-js/flowchart-v2/SVG`；未双主题目检。
- `quarto render` / 预览未跑；`book/_quarto.yml` 已加本章，但未渲染验证。
- `.github/workflows/chl05.yml` 未在 Actions 实跑；Linux/macOS 未验证。
- 未 commit、未发布；`published.txt` 未加本章。

## G1–G8

| 门 | 结论 | 说明 |
|---|---|---|
| G1 结构 | 静态通过 | 8 节 + 章末；跨章引用静态核对；Quarto 未渲染 |
| G2 代码 | 通过（主编/试读复核） | ruff/format 通过、pytest 33 passed、8 skipped、smoke PASS；本会话未复跑 |
| G3 事实 | 通过（本机复核） | 读数已回填；`nn.RMSNorm` 可用；裁剪公式补 `min(1, ...)` |
| G4 教学 | 静态通过 | 3 个概念簇；L1→L2→L3；必做 1–2 为 L1、3–6 为 L2 |
| G5 一致 | 静态通过 | 16 维口径统一；基础上第 28/29/30 章回链已修 |
| G6 工程 | 通过（主编复核） | requirements 锁版本并含 torch CPU；pyproject 不声明 torch，README 明确唯一入口；CI 配置存在但未实跑 |
| G7 时效/算力 | 通过 | 工具层链接已补；章末主流做法声明；CPU-only |
| G8 AI 审查 | 有记录 | 本记录列出未运行项与残余风险 |

## 跨章修订记录

- `book/foundation-lower/02-pytorch-basics.qmd:273`：已把“模块守卫第 5 章再讲”
  替换为“守卫本身已在基础上第 5 章讲过”；改后需重读整段、重渲染该章确认
  无断链（本轮未渲染）。
- E5 §4 跨册表已补“基础·下第 5 章”。
