# ch19 NumPy 参考实现

## 1. 这是什么

`code/shiguang/foundation/ch19/` 是第 19 章的参考实现：把第 4 章以来的 8 行商品表和一条教学合成价格序列，从 Python 循环搬进 NumPy 数组，演示 ndarray、形状/轴、向量化、广播，以及“一张商品图就是三维数组”。

- `data.py`：7 个可解析价格、100 万条合成价格、4×6 品类矩阵、合成图数组。
- `baseline.py`：纯 Python 循环的均值/异常计数基线。
- `arrays.py`：ndarray 属性、索引、切片、轴。
- `vectorize.py`：向量化函数、布尔掩码、`np.where`。
- `broadcast.py`：按行/按列归一化，正确与错误的轴对照。
- `make_image.py`：生成/读取 PNG，生成书内图 19.3 的示意模板。
- `figure_19_3.svg`：正文图 19.3 的示意模板。
- `image_ops.py`：裁剪、翻转、亮度、灰度、通道均值、缩小。
- `main.py`：命令行入口。
- `practice.py`：练习起点，4 个 TODO；默认测试跳过。

本章不访问网络，不需要 API key；商品表字段仍是 `item_id`、`title`、`price`、`condition`、`category`，SP007 的价格是“面议”，解析时跳过。100 万条价格是**合成价格序列**，不是平台历史数据/真实规模；合成图也不是真实商品图片。详见 `docs/case-shiguang.md` §6.2。

数据说明（非正式数据卡）：

- 合成价格：`data.py` 的 `make_prices()`，`seed=42`，`lognormal(mean=5.0, sigma=0.6)` → `clip(1, 5000)` → `round(2)`；长度默认 100 万。
- NumPy 版本以 `requirements.txt` 和本机安装为准；同 seed 不保证跨 NumPy 版本逐位一致。
- 4×6 品类矩阵是构造示例；合成图由 `make_image_array()` 生成，不读取外部图片。

## 2. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 安装 NumPy/Pillow 需要联网一次；运行时不联网。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux 未验证。

## 3. 安装

先把本书仓库的 `code/shiguang/foundation/ch19` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch19
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果 `python --version` 不是 3.12，用 `py -3.12 -m venv .venv` 创建。激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 4. 运行与预期输出

```powershell
python main.py baseline
python main.py vectorized
python main.py arrays
python main.py broadcast
python main.py image
python main.py benchmark
```

`arrays` 的确定性输出：

```text
prices = [300  80 450  25  45 120 199]
prices.describe = {'shape': (7,), 'ndim': 1, 'size': 7, 'dtype': 'int64', 'itemsize': 8, 'nbytes': 56}
prices[0] = 300
prices[-1] = 199
prices[1:4] = [ 80 450  25]
prices[prices > 100] = [300 450 120 199]
matrix.shape = (4, 6)
matrix.dtype = int64
matrix[0, 0] = 300
matrix[1, :3] = [25 39 18]
matrix[:, 0] = [300  25  80 120]
matrix.sum(axis=0) = [ 525  794  517  909 1330  649]
matrix.sum(axis=1) = [2806  179  559 1180]
matrix.mean(axis=1) = [467.67  29.83  93.17 196.67]
matrix.mean(axis=1, keepdims=True).shape = (4, 1)
matrix.reshape(6, 4).shape = (6, 4)
matrix.T.shape = (6, 4)
np.array([1, 2.5]).dtype = float64
small.dtype/itemsize/nbytes = int8 1 3
```

`broadcast` 的确定性输出（数值保留两位）：

```text
row_means.shape = (4, 1)
row_means = [467.67  29.83  93.17 196.67]
normalized.shape = (4, 6)
column_means.shape = (1, 6)
column_means = [131.25 198.5  129.25 227.25 332.5  162.25]
broadcast_shapes((4,1),(1,6)) = (4, 6)
row_means.nbytes = 32
np.tile(row_means, (1,6)).nbytes = 192
```

`baseline`/`vectorized` 输出形如：

```text
baseline: n=1000000 mean=<数值> outliers=<整数> seconds=<秒>
vectorized: n=1000000 mean=<数值> outliers=<整数> seconds=<秒>
same_result=True outliers_equal=True
```

均值、异常计数和耗时随 NumPy 版本、机器和 seed 变化；不要照抄数值。`benchmark` 只打印循环版和 NumPy 版的中位数，不做性能断言。

`image` 的确定性部分：

```text
image.shape/dtype = (240, 320, 3) uint8
image[0, 0] = [205 205 225]
crop.shape = (160, 200, 3)
flip.shape = (240, 320, 3)
gray.shape/dtype = (240, 320) uint8
channel_means = [169.65 170.39 180.46]
downscale.shape = (60, 80, 3)
```

`channel_means` 的末两位可能因浮点四舍五入差 0.01。

运行后会在 `data/sample_image.png` 生成合成图，在 `exports/` 生成 `crop.png`、`gray.png`、`bright.png`。这些是运行产物，不进 Git。

## 5. 书内图 19.3

```powershell
python make_image.py --book-figure
```

会把 `figure_19_3.svg` 的示意模板写到 `assets/images/ch19/fig-19-3-image-grayscale.svg`，也就是正文引用的文件。它是示意图，不是逐像素的数组输出；要生成真实的 PNG 单图，用 `python make_image.py --out <路径>`（需要 Pillow），并自行决定是否替换正文图。

## 6. 测试与检查

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

预期：`test_data.py`、`test_arrays.py`、`test_vectorize.py`、`test_broadcast.py`、`test_image.py` 通过；`test_practice.py` 的 4 条练习测试默认跳过。具体条数以本机为准。性能基准不进 pytest，避免机器差异导致 CI 抖动。

清理检查：在本书仓库根目录可用 `git status --short --ignored`（`!!` 是被忽略项）；如果按第 3 节把 ch19 复制到练习目录（不是 Git 仓库），用 PowerShell `Get-ChildItem -Recurse -Force -Directory | Where-Object { $_.FullName -notmatch '[\\/]\.venv[\\/]|[\\/]\.git[\\/]' -and $_.Name -in "__pycache__",".pytest_cache",".ruff_cache","exports" }` 查缓存/导出，再用 `Get-ChildItem -Recurse -Force -File | Where-Object { $_.FullName -notmatch '[\\/]\.venv[\\/]|[\\/]\.git[\\/]' -and $_.Length -gt 1MB }` 查大文件。

## 7. 边界

- 本章只讲 ndarray、形状/轴、向量化、广播和图像数组；不教矩阵乘法/点积/`np.linalg`（第 23 章）、Pandas（第 20 章）、可视化（第 22 章）、导数（第 26 章）。
- `price` 是原始文本；合成价格序列只沿用“卖家挂牌价”的语义，不回写 `products.csv`、不新增字段。
- NumPy 不是“一定更快”：小数组上 Python 循环可能更快；向量化仍是 O(n)，可能受内存带宽限制。
- 性能数字只代表本机量级；Windows 优先；macOS/Linux/CI 未验证。
