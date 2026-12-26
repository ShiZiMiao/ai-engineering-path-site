# ch27 交付检查清单

## 代码

- [x] `data.py` / `split.py` / `fit.py` / `main.py` / `make_figures.py` / `practice.py` 已写
- [x] 类型注解与 docstring
- [x] 参数校验与明确报错
- [x] 训练集拟合 min-max，验证/测试只变换
- [x] `practice.py` 6 个 TODO + 2 个 L3 TODO；测试默认 skip
- [ ] 本机运行 `python main.py table/split/fit/overfit/check`
- [ ] 本机运行 `python main.py figures` 并覆盖书内 SVG
- [ ] 本机运行 `python -m pytest -q`
- [ ] 本机运行 `ruff check .` / `ruff format --check .` / `python -m compileall -q .`

> 说明：2026-12-11 多次尝试执行以上命令，Bash 对 Python/ruff 的执行权限未授予；四项保持未勾选，不能写“本机已跑”。

## 文档

- [x] `README.md`：安装、运行、预期输出、测试、边界
- [x] 数据口径：合成样本、seed、生成顺序、0.85、不复现 260/280
- [x] 边界：非 P1、非指标、非泄漏、非特征工程
- [ ] 实际输出与 README 对齐（跑完后补）

## 图表

- [x] `make_figures.py` 能写 light/dark PNG + SVG
- [ ] 书内 `fig-27-3-overfitting-{light,dark}.svg` 由代码生成（当前待跑）
- [x] 图 27.1/27.2 手写 SVG，light/dark

## 发布前

- [ ] 全量 pytest/ruff/compileall
- [ ] Quarto 渲染
- [x] CI `.github/workflows/ch27.yml` 已写
- [ ] CI 实际触发通过
- [ ] 发布配置与 `published.txt`（需主编授权）
