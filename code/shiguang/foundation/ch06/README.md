# ch06 商品 CSV 清洗工具（调试与测试版）

- Python：3.12；不是 3.12 用 `py -3.12 main.py`
- 环境：在 `ch06` 建自己的 `.venv`（步骤回第 2 章 §5）；运行 `main.py` 不需要第三方包，跑测试需要 pytest
- 运行：本书示例在 `code/shiguang/foundation/ch06`；复制到自己的练习目录（如 `D:\shiguang\ch06`）后，按下面的命令运行，也可把路径换成实际目录
- 输入：`config.json` 指定 `products.csv`；5 列：`item_id,title,price,condition,category`
- 输出：终端摘要；`clean_products.csv`（7 行有效记录）；`report.json`（统计与跳过明细）
- 测试：`test_parsing.py` 至少 6 个测试；`python -m pytest -q`
- 数据：教学合成表；机械键盘 300、九成新来自案例；`products_new.csv` 的 `1,299元` 为千分位教学构造用例，不参与主运行
- 生成物：`clean_products.csv`/`report.json` 由脚本生成，可删除后重跑，重跑结果应与提交一致
- 边界：只处理 UTF-8 CSV；标题可含逗号（`csv` 模块处理）；面议/负价/坏行跳过并记录；价格里的逗号按千分位删除，不支持逗号作小数点；不处理 Excel、数据库、大文件

## 首次运行

```powershell
cd D:\shiguang\ch06
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
python -m pytest -q
```

激活被策略拦住时，把 `python -m pip install -r requirements.txt`、`python main.py`、`python -m pytest -q` 里的 `python` 换成 `.\.venv\Scripts\python.exe`。`requirements.txt` 里只有 pytest，运行 `main.py` 本身不需要它。

## 工程检查

- 在仓库根目录：`ruff check code/shiguang/foundation/ch06`、`python -m compileall -q code/shiguang/foundation/ch06`。
- 复制到 `D:\shiguang\ch06` 的副本：只跑 `python -m compileall -q .`；不要在副本里直接跑 `ruff check .`，import 分组会随工作目录变化而报 I001（第 13 章用 pyproject 配置）。

## 调试用表

- `products_new.csv`：3 行教学构造数据；SP101 的价格写成 `"1,299元"`，用来复现“不报错但算错”。
- `python repro.py`：读 `products_new.csv`，打印有效件数与平均价；修复前 45.30 元，修复后 477.97 元。
- `python repro_price.py`：三行最小复现，只打印 `parse_price("1,299元")` 的结果；修复前 1.0，修复后 1299.0。

## 边界表复跑

在 `ch06` 目录运行：

```powershell
python -c "import csv; from parsing import clean_rows; rows=list(csv.DictReader(open('products_edge.csv', encoding='utf-8', newline=''))); p,s=clean_rows(rows); print(len(p), len(s))"
```

输出 `2 2`（2 有效/2 跳过）。

## 数据说明

- 来源：手工构造；5 字段见第 4 章表 4.5；8 行数据中 SP007 价格为“面议”
- 行数：主表表头 1 行 + 数据 8 行；有效 7 件，跳过 1 行
- 已知限制：只支持 UTF-8；表头必须固定；价格只取第一个数字；逗号按千分位删除
- 隐私：合成数据，不含真实个人信息
