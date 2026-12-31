# ch23 交付检查清单

> `[x]` = 复核环境已验证；`[ ]` = 未验证/待补。详细证据见 `review-record.md`。

## 数据

- [x] `products.csv` 从 ch22 复制，8 行 5 字段，逐字节一致。
- [x] 8×6 特征矩阵；6 个特征名固定。
- [x] `SP007` 价格按中位数 120 插补，并标 `imputed`。
- [x] 成色 0/1/2 有序编码；四品类 one-hot；价格 min-max。
- [x] 正文/README 标「合成教学数据，不是平台真实特征/嵌入，不用于 P1」。
- [x] 不新增用户表/订单表；不构造用户相似度。

## 代码

- [x] `python main.py features` 输出 `(8, 6)`、6 个特征、`imputed = ['SP007']`（复核环境）。
- [x] `python main.py vectors` 输出 3-4-5 例子、点积、余弦、归一化（复核环境）。
- [x] `python main.py similarity` 输出原始/缩放 top-3、8×8 矩阵、对角线/对称检查（复核环境）。
- [x] `python main.py svd` 输出 6 个奇异值、能量、累计能量、k=1..6 相对误差、`(8,2)` 投影（复核环境）。
- [ ] `python main.py figures` 写出 3 张图 × 2 主题的 PNG 与书内 SVG（未跑；`tests/test_figures.py` 待跑）。
- [x] `python main.py check` 通过（复核环境）。
- [x] 零向量、`k` 越界、形状不匹配有明确异常（测试/静态检查）。
- [x] 类型注解、docstring、logging；代码块 ≤30 行（正文）。

## 测试与工程门

- [x] 既有 `python -m pytest -q` 通过（4 个 practice 测试 skip；复核环境）。
- [ ] 新增 `tests/test_figures.py` 待 pytest 验证。
- [x] `ruff check --no-cache .` 通过（读者环境）。
- [x] `ruff format --check --no-cache .` 通过（读者环境）。
- [ ] `python -m compileall -q .` 未跑。
- [x] `README.md` 能让他人从零跑起来。
- [x] `review-record.md` 已回写本轮复核结果与未跑项。
- [x] `exports/`、`.venv/`、`__pycache__/` 不进 Git。
- [ ] 章内 CI 未在 CI 环境跑。

## 图表

- [x] 图 23.1 表→矩阵示意；图 23.2 二维向量夹角；图 23.3 相似度热力图；图 23.4 能量分布；图 23.5 二维投影。
- [x] 每图回答一个明确问题；图注写 n=8、6 特征、`SP007` 插补。
- [x] 图 23.3–23.5 有 light/dark 两版；双主题视觉渲染未验证。
- [x] `fig-alt` 齐全；颜色不只靠红绿；热力图用感知均匀色图。
- [x] 不用双轴图；奇异值/能量用两个子图或分组柱。
- [x] 不做装饰性动画。

## 文档同步

- [x] `book/foundation-upper/23-linear-algebra-intuition.qmd` 进 `_quarto.yml`（ch22 后、附录前）。
- [x] `DEPENDENCIES.md` 补第 23 章行。
- [x] `GLOSSARY.md` 补向量/矩阵/范数/余弦/SVD/降维等术语。
- [x] `docs/case-shiguang.md` §6.5 已登记。
- [x] `published.txt` / `_quarto-publish.yml` 不改。
- [x] 未 commit/push。
