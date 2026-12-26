# ch23 review record

> 状态：内容评审通过（主编 + 读者）；工程门/渲染门待补（本轮收尾后未复跑）。

## 1. 意图

把第 4 章/第 22 章的 8 行商品表变成 8×6 教学特征矩阵，演示向量、范数、余弦相似度、相似度矩阵，以及 SVD 低秩近似与线性二维投影。

## 2. 改动

- 新增 `code/shiguang/foundation/ch23/`：`features.py`、`vectors.py`、`similarity.py`、`svd_demo.py`、`main.py`、`make_figures.py`、`practice.py`、`tests/`、`README.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、章内 CI。
- `products.csv` 从 ch22 复制；未改 ch01–ch22。

## 3. 我跑了什么

复核环境 1（主编复跑）：Python 3.12.10 + NumPy 2.5.5 + matplotlib 3.11.2。

- `python main.py features` / `vectors` / `similarity` / `svd` / `check`：通过；`check: ok`。
- `python -m pytest -q`：通过（4 个 practice 测试 skip）。
- `svd` 实际输出：`s = [2.3895, 1.7040, 1.4304, 1.0000, 0.7333, 0.0915]`；前两个方向能量约 46.8% + 23.8%。

复核环境 2（读者试读）：Python 3.13.13 + NumPy 2.5.1。

- `ruff check --no-cache .`：通过。
- `ruff format --check --no-cache .`：通过。
- `pytest`：环境未安装 pytest，未复跑。

本轮修改（`top_k_similar` 正文接口、图 23.5 方向、表 23.4 六行、`tests/test_figures.py`、`main.py` 六位小数）后，主路径尚未再复跑；新增 figures smoke test 待 pytest 验证。

未跑：`python main.py figures`、`python -m compileall -q .`、CI、`quarto render book`、双主题视觉检查。

## 4. 我查了什么

- 数据：价格中位数 120；8×6 形状；`SP007` 插补；成色 0/1/2；四品类 one-hot；min-max 范围。
- 数学：3×2 矩阵 `A=[[1,0],[0,1],[1,1]]` 的 `s=[√3,1]`、rank-1 近似 `[[0.5,0.5],[0.5,0.5],[1,1]]`、能量 75%、相对误差 50%。
- 8×6 矩阵：`s=[2.3895, 1.7040, 1.4304, 1.0000, 0.7333, 0.0915]`；表 23.4 按这组值补成 k=1..6 六行（47/24/17/8/4/0.07%）。
- 原始尺度余弦：`SP001` 约 0.99999，四位小数显示为 `1.0000`；正文改用“>0.9999”，脚本改六位小数。
- 缩放后 `SP003` 的 top-2 为 `SP001`（约 0.902）与 `SP008`（约 0.677）；`SP006`/`SP007` 特征相同，余弦并列。
- 静态检查：导入路径、函数签名、shape 规则、`full_matrices=False`、`keepdims=True`、零向量/越界异常。
- 本轮修改后未复跑：`pytest`、`figures`、`compileall`、Quarto、双主题视觉。

## 5. 发现

- 原始价格尺度会压过成色/品类，余弦全挤在 0.999 附近；这是本章的核心失败示例。
- `SP004`（图书）没有共同非零列，与其他商品余弦为 0；余弦 0 表示“没有共同方向”，不是“相反”。
- `SP006` 与 `SP007` 特征完全相同，余弦为 1；top-k 只能给出其中一个，正文要说明并列。
- SVD 的 `U` 第 k 列和 `Vt` 第 k 行可同时变号；只翻转一侧会改变重构结果。
- 图 23.5 的参考图与 `main.py svd` 的符号方向不一致；本轮已把横轴镜像到“数码在左”，并按实际符号把生活用品移到左下方，正文/图注同步。

## 6. 结论

**本轮未复跑，不能签收。** 此前复核环境跑通 `features`/`vectors`/`similarity`/`svd`/`check` 与 `pytest`，读者环境跑通 `ruff`/`format`；但本轮修改（`top_k_similar` 正文、图 23.5 方向、表 23.4、`tests/test_figures.py`、`main.py` 六位小数与书内 SVG 路径）后尚未复跑。`figures`、`compileall`、CI、Quarto、双主题也未跑；当前可引用范围仅限此前版本，本轮改动需在可执行环境复跑后再签“接受”。

## 7. 残余风险

- P1：`figures` smoke test、`compileall`、CI、Quarto 渲染、双主题视觉未验证；图 23.3–23.5 已有 light/dark SVG，23.1/23.2 为单版示意。
- P1：本轮修改后主命令/pytest 未再复跑；新增 `tests/test_figures.py` 待验证。
- P2：`requirements.txt` 的 NumPy 版本按复核环境可用版本暂定；安装失败需按实际版本调整。
- P2：macOS/Linux/CI/中文字体未验证。
- P2：表 23.4 已补 6 行，但具体数值以 `main.py svd` 复跑为准。
