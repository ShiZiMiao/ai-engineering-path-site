# ch23 线性代数直觉参考实现

## 1. 这是什么

`code/shiguang/foundation/ch23/` 是第 23 章的参考实现：把第 4 章/第 22 章的 8 行商品表变成 8×6 教学特征矩阵，算范数、点积、余弦相似度与相似度矩阵，并用 SVD 做低秩近似和线性二维投影。

- `products.csv`：从 ch22 复制，8 行 5 字段；同一份合成教学样本。
- `features.py`：解析 `price`/`condition`/`category`，构造 8×6 特征矩阵；`SP007` 价格按中位数 120 插补。
- `vectors.py`：`l2_norm`、`l1_norm`、`dot`、`cosine_similarity`、`normalize_rows`、`cosine_matrix`。
- `similarity.py`：`top_k_similar(matrix, ...)`，`matrix` 是 8×6 特征矩阵（不是 8×8 相似度矩阵）；内部先算余弦，再排除自身。
- `svd_demo.py`：SVD、rank-k 重构、能量占比、相对误差、二维投影。
- `main.py`：CLI，`features` / `vectors` / `similarity` / `svd` / `figures` / `check`。
- `make_figures.py`：生成 3 张数据图 × light/dark 的 PNG（`exports/`）与书内同名 SVG（`assets/images/ch23/`，目录存在时）。
- `practice.py`：4 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只访问本地文件，不联网，不需要 API key，不需要 GPU。

## 2. 数据与口径

数据登记在 `docs/case-shiguang.md` §6.5「第 23 章线性代数教学特征矩阵」；来源是 §6.1 的 5 字段 schema + 第 4 章 PRODUCT_CSV / `code/shiguang/foundation/ch22/products.csv` 的 8 行。

| 项 | 设定 |
|---|---|
| 规模 | 8 个商品 × 6 个特征 |
| 价格 | `SP001` 300、`SP002` 80、`SP003` 450、`SP004` 25、`SP005` 45、`SP006` 120、`SP007` 面议、`SP008` 199 |
| 缺失 | `SP007` 的 `price` 为「面议」/None；按其余 7 个价格中位数 120 插补，仅本矩阵有效 |
| 成色 | 八成新=0、九成新=1、全新=2，再除以 2 放到 0–1 |
| 品类 | `数码`、`图书`、`生活用品`、`家具` 四列 one-hot |
| 缩放 | 价格按列 min-max 到 0–1；成色除以 2；one-hot 保持 0/1 |
| 边界 | 合成教学数据；不是平台真实特征/嵌入；不是平台真实规模；不用于 P1 真实定价；编码/插补是教学选择 |

## 3. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 运行时依赖 `numpy`、`matplotlib`；开发依赖 `pytest`、`ruff`，安装需要联网一次。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux/CI/中文字体未验证。

## 4. 安装

先把本书仓库的 `code/shiguang/foundation/ch23` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch23
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 5. 运行与预期输出

```powershell
python main.py features
python main.py vectors
python main.py similarity
python main.py svd
python main.py figures
python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`python main.py features` 的关键输出：

```text
shape = (8, 6)
features = ['price_scaled', 'condition_scaled', 'cat_数码', 'cat_图书', 'cat_生活用品', 'cat_家具']
imputed = ['SP007']
```

`python main.py similarity` 的关键输出（数值以本机为准；下面是参考实现的结构）：

```text
raw top3 for SP003:
  SP001 0.99999...   # 六位小数，仍小于 1
  ...
scaled top3 for SP003:
  SP001 0.901...
  SP008 0.676...
  SP006 0.154...  # 或 SP007，二者特征相同，余弦并列
similarity matrix: shape=(8, 8), diagonal=[1. 1. 1. 1. 1. 1. 1. 1.], symmetric=True
```

`python main.py svd` 的关键输出（数值以本机为准）：

```text
singular_values = [2.3895, 1.7040, 1.4304, 1.0000, 0.7333, 0.0915]
energy_share = [0.4678, 0.2379, 0.1676, 0.0819, 0.0441, 0.0007]
cumulative_energy = [0.4678, 0.7057, 0.8733, 0.9552, 0.9993, 1.0000]
k=1 relative_error=0.7295
k=2 relative_error=0.5425
...
projection =
[[-1.2268  0.3768]
 ...
]
# 这里只展示第一行与形状 (8,2)；完整 8 行由 `python main.py svd` 打印。
# 坐标正负号随 SVD 符号约定可能不同，分组关系不变。
```

## 6. 测试

```powershell
python -m pytest -q
```

测试覆盖：

- 特征矩阵形状 `(8,6)`、6 个特征名、`SP007` 插补、无 NaN、每列 0–1、one-hot 每行和为 1。
- `l2_norm([3,4])=5`、点积、余弦 1/0/−1、零向量报错、行归一化。
- 8×8 相似度矩阵、对角线 1、对称、`SP003` 的 top-2 是 `SP001`/`SP008`、原始尺度 top-3 全部 >0.99。
- 3×2 小矩阵 `s=[√3,1]`、rank-1 能量 75%/误差 50%、`k=6` 重构误差约 0、投影形状 `(8,2)`。
- `tests/test_figures.py`：`tmp_path` 生成 6 个 PNG，断言存在且非空；书内 SVG 模式生成 12 个文件。
- `tests/test_practice.py` 默认 skip；填完一个 TODO 去掉对应 skip。

## 7. 边界与未验证

- 8 行商品表与派生特征矩阵是合成教学数据；不是平台真实特征/嵌入，也不是平台真实规模。
- `SP007` 的中位数 120 插补、成色 0/1/2 编码、四品类 one-hot、min-max 都是本章固定配方/教学选择，不是平台规则。
- 本章只用商品表，不用订单表；订单样本没有 `user_id`，不构造用户相似度。
- 本章不做推荐系统，不做 PCA/t-SNE，不做聚类/异常；这些在第 32 章《无监督》与方向 B。
- Windows 优先；macOS/Linux/CI/中文字体未在本机逐一验证，报告里写「未验证」。
- 具体版本以 `requirements.txt` 为准；若安装失败，按错误信息调整到可用的 NumPy/matplotlib 版本，并记录实际版本。
