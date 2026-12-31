# ch24 交付检查清单

> `[x]` = 已复核；`[ ]` = 未验证/待补。详细证据见 `review-record.md`。

## 数据

- [x] `orders.csv`/`products.csv` 从 ch22 复制，字段与口径一致。
- [x] 60 原始明细 / 56 唯一明细 / 44 订单 / 8 商品 / 39 金额行 / 8060 GMV 写死并核对。
- [x] 订单状态 32/6/4/2、明细状态 44/6/4/2、品类 20/13/14/7/2 写死并核对。
- [x] 44=32+12、56=44+12；12 个双明细订单都是已完成。
- [x] 39=44−5；39/56=69.6% 只叫“成交额可用明细占比”。
- [x] 2×2 16/4/28/8 + 合计；非数码含未匹配 2 行；26/34=76.5% 只作对照。
- [x] 正文/README 标“合成教学样本；订单级 32/44 是样本教学口径，不是平台完成率”。
- [x] 贝叶斯 1%/90%/5%、10,000、15.4%/66.7% 标构造示例。

## 代码

- [ ] `python main.py summary` 未在本轮执行（需复核环境）。
- [ ] `python main.py distributions` 未在本轮执行。
- [ ] `python main.py expectation` 未在本轮执行。
- [ ] `python main.py bayes` 未在本轮执行。
- [ ] `python main.py sampling` 未在本轮执行。
- [ ] `python main.py info` 未在本轮执行。
- [ ] `python main.py figures` 未在本轮执行；书内 4 图先用手写 SVG 占位，待脚本复跑覆盖/核对。
- [ ] `python main.py check` 未在本轮执行。
- [ ] `pytest`、`ruff check`、`ruff format --check`、`compileall` 未在本轮执行。

## 测试与工程门

- [ ] `python -m pytest -q` 未跑。
- [ ] `ruff check .` 未跑。
- [ ] `ruff format --check .` 未跑。
- [ ] `python -m compileall -q .` 未跑。
- [x] `README.md` 记录安装、命令、预期输出与边界。
- [x] `review-record.md` 记录本轮未跑项。
- [x] `exports/`、`.venv/`、`__pycache__/` 在 `.gitignore`。
- [ ] 根 `.github/workflows/ch24.yml` 未在 CI 环境跑；章内 `ci.yml` 只是随章副本，GitHub 不执行嵌套 workflow。

## 图表

- [x] 图 24.1 二项 PMF；图 24.2 采样模拟；图 24.3 贝叶斯树；图 24.4 熵曲线。
- [x] 每图有 light/dark 两版；图注写 n/p/构造示例。
- [x] `fig-alt` 齐全；颜色不只靠红绿；贝叶斯树用文字/形状辅助。
- [x] 不用双轴图；不做动画。
- [ ] 代码生成图与手写 SVG 的一致性未验证（本轮未跑 `figures`）。

## 文档同步

- [x] `book/foundation-upper/24-probability-intuition.qmd` 进 `_quarto.yml`（ch23 后、附录前）。
- [x] `DEPENDENCIES.md` 补第 24 章行，缺口改为“第 25 章以后”。
- [x] `GLOSSARY.md` 补随机变量/分布/期望/方差/条件概率/贝叶斯/采样/熵等术语。
- [x] `published.txt` / `_quarto-publish.yml` 不改。
- [x] 未 commit/push。
- [x] `docs/case-shiguang.md` §6.6 已登记；正文/README 只引用 §6.3/§6.4/§6.6。
