# 第 37 章工程门清单

- [x] 正文路径：`book/foundation-lower/01-perceptron-to-neural-network.qmd`
- [x] 代码路径：`code/shiguang/foundation/ch37/`
- [x] 图片路径：`book/assets/images/ch37/`（4 组 × light/dark）
- [x] 正文 8 个编号 H2 + 1 个 unnumbered 章末块
- [x] 概念预算 3 个：C01-1 感知机/线性可分、C01-2 隐藏层/表示、C01-3 反向传播/梯度
- [x] L1/L2/L3 分层，L3 标 🔴 可跳过
- [x] 前置 19/23/26/27/29/30；13/15 在折叠 callout
- [x] 术语首次定义；已有术语回链，不重复定义
- [x] 练习分必做/选做/挑战，验收分 L1/L2/L3
- [x] `data.py` / `nn_numpy.py` / `main.py` / `make_figures.py` / `practice.py`
- [x] `tests/`：数据、前向、反向/梯度检查、训练（4/4 + `<0.01`）、数值稳定；练习逐函数 skip
- [x] `README.md` / `DATA_NOTES.md` / `pyproject.toml` / `requirements.txt`
- [x] `review-record.md`（代码审查）与 `review-record/chl01.md`（章节审查）
- [x] `GLOSSARY.md` / `DEPENDENCIES.md` / `STYLE.md` 同步
- [x] 跨章引用：回链 19/23/26/27/29/30/13/15/6；前向本书后半第 2/3/5/6/7/8/11 章；E5 §2.3
- [x] 4 组 SVG 的 alt 文本、正文引用与图注
- [x] 1/n 口径：手算、`nn_numpy.py`、`grad_check` 三处一致
- [x] 历史只写 1969 XOR、1986 反向传播，各一句并给链接
- [x] §1 标“构造示例，不是平台规则”；未新增案例字段

## 未验证（写作会话未执行）

- [x] `python main.py train` / `predict` / `grad_check`（主编复跑通过）
- [x] `pytest -q`（主编复跑：13 passed、6 skipped）
- [x] `ruff check .` / `ruff format --check .`（主编复跑通过）
- [ ] `python -m compileall -q .`（未单独记录）
- [ ] `python make_figures.py` 生成/覆盖 SVG
- [ ] `quarto render book` 与图片路径
- [ ] `.github/workflows/ch37.yml` 在 CI 上跑通
- [ ] macOS / Linux / 真机深色主题
- [x] seed=7 已由主编复跑：`loss: 0.7462 -> 0.0022`、4/4；其他 seed 未验证

主编第 3 轮复跑：`ruff/format` 通过、`pytest` 13 passed/6 skipped、`train`/`grad_check` 通过；
本轮已修 import 顺序、`test_numerics`、`test_practice` 逐函数测试、`test_train`、`main.py` 退出码。

未验证项已在 `review-record/chl01.md` 与 `code/shiguang/foundation/ch37/review-record.md`
中如实标注；不得把“代码已写”说成“已跑通”。
