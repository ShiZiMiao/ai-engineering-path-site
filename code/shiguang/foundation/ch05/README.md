# ch05 商品 CSV 清洗工具

- Python：3.12；不是 3.12 用 `py -3.12 main.py`
- 环境：在 `ch05` 建自己的 `.venv`（步骤回第 2 章 §5）；本章没有第三方依赖
- 运行：本书示例在 `code/shiguang/foundation/ch05`；复制到自己的练习目录（如 `D:\shiguang\ch05`）后，按下面的命令运行，也可把路径换成实际目录
- 输入：`config.json` 指定 `products.csv`；5 列：`item_id,title,price,condition,category`
- 输出：终端摘要；`clean_products.csv`（7 行有效记录）；`report.json`（统计与跳过明细）
- 数据：教学合成表；机械键盘 300、九成新来自案例，其余价格为教学值；无真实个人信息
- 生成物：`clean_products.csv`/`report.json` 由脚本生成，可删除后重跑，重跑结果应与提交一致
- 边界：只处理 UTF-8 CSV；标题可含逗号（`csv` 模块处理）；面议/负价/坏行跳过并记录；不处理 Excel、数据库、大文件；练习用 `products_edge.csv` 测试引号、坏价格、缺字段，不参与主运行

## 首次运行

```powershell
cd D:\shiguang\ch05
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

激活被策略拦住时，把 `python -m pip install -r requirements.txt` 和 `python main.py` 里的 `python` 换成 `.\.venv\Scripts\python.exe`。`requirements.txt` 只有注释，不会装第三方包。

## 数据说明

- 来源：手工构造；5 字段见第 4 章表 4.5；8 行数据中 SP007 价格为“面议”
- 行数：表头 1 行 + 数据 8 行；有效 7 件，跳过 1 行
- 已知限制：只支持 UTF-8；表头必须固定；价格只取第一个数字；不处理千分位
- 隐私：合成数据，不含真实个人信息
