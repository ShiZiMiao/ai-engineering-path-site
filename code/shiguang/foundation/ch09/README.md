# ch09 数据结构进阶（链表、BST、图、1D DP）

- Python：3.12；不是 3.12 用 `py -3.12 main.py`
- 环境：在 `ch09` 建自己的 `.venv`（步骤回第 2 章 §5）；运行 `main.py` 不需要第三方包；跑测试需要 pytest，工程检查需要 ruff
- 运行：本书示例在 `code/shiguang/foundation/ch09`；复制到自己的练习目录（如 `D:\shiguang\ch09`）后，按下面的命令运行
- 输入：`products.csv`，5 列：`item_id,title,price,condition,category`；8 行数据，SP007 价格为“面议”；`data.py` 里另有 13 条 `VIEWS` 浏览记录和 7 天 `PRICE_CHANGES`
- 输出：终端摘要；测试结果
- 数据：8 行商品表沿用第 4 章以来（第 5–8 章同表）；`VIEWS` 13 条（U1–U7，SP001–SP008）与 `PRICE_CHANGES` 是教学构造，不是平台真实日志或时间序列；U1–U7 为虚拟编号，不含个人信息
- 边界：只处理 UTF-8 CSV；价格支持 `300元`、`￥300`、`1,299元`；`面议` 和无法解析的价格跳过并记录；BST 约定相同价格不重复插入；图是无向图，BFS/DFS 只覆盖起点所在连通分量

## 首次运行

```powershell
cd D:\shiguang\ch09
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
python -m pytest -q
```

激活被策略拦住时，把 `python -m pip install -r requirements.txt`、`python main.py`、`python -m pytest -q` 里的 `python` 换成 `.\.venv\Scripts\python.exe`。`requirements.txt` 里有 pytest 和 ruff；运行 `main.py` 本身不需要它们。

## 代码结构

| 文件 | 职责 |
|---|---|
| `structures.py` | 单链表 `Node`、BST `TreeNode`、邻接表、BFS/DFS、1D DP |
| `data.py` | 读 `products.csv`；内联 `VIEWS` 与 `PRICE_CHANGES` |
| `main.py` | 解析价格、建树/建图、串起四个演示 |
| `test_structures.py` | 链表、BST、图、DP 的边界测试 |
| `products.csv` | 第 4 章以来（第 5–8 章同表）的 8 行主表 |
| `requirements.txt` | pytest 与 ruff |

## 预期结果

```text
读取 8 行商品，7 件有有效价格
跳过：SP007（面议）
链表：['SP001', 'SP002', 'SP003'] -> 反转 -> ['SP003', 'SP002', 'SP001']
BST 中序价格：25.0 45.0 80.0 120.0 199.0 300.0 450.0
BST 中序对照 sorted()：True
BST 层序价格：300.0 80.0 450.0 25.0 120.0 45.0 199.0
BST 层数：4
查找 120.0：True（SP006）
查找 100.0：False
图节点数：8
图 BFS（SP001）：['SP001', 'SP002', 'SP004', 'SP003']
图 DFS（SP001）：['SP001', 'SP002', 'SP003', 'SP004']
连通分量：3
最大连续涨幅：27（第 1–5 天）
```

`python -m pytest -q` 参考 20 passed，以本机为准；条数不是硬指标，全绿才是。

## 测试覆盖

- 链表：空链、单节点、多节点、头插、反转。
- BST：空树/单节点、插入、查找命中/未命中、重复价格不插入、四种遍历、高度、升序插入退化。
- 图：8 个节点、孤立节点 SP008、BFS/DFS 顺序、3 个连通分量、未知起点报错。
- DP：主序列 27、单元素、全负、空列表报错、暴力版对照。

## 工程检查

在本书仓库根目录跑：

```powershell
ruff check code/shiguang/foundation/ch09
ruff format --check code/shiguang/foundation/ch09
python -m compileall -q code/shiguang/foundation/ch09
```

## 刷题记录

从本章起继续每周 2 题（慢速 1 题）；题目从链表/树/图/DP 四类中选，至少留 1 条记录：

| 题目来源/题号或本章任务名 | 模式 | 时间复杂度 | 卡点 |
|---|---|---|---|
|  |  |  |  |

四栏里“卡点”最重要：写清卡在哪、最后怎么过的；只写“AC”对下次没有帮助。题单、单题循环和错题本见 E5 第 1 章，题型模板见 E5 第 2 章；这是练习节奏，不是就业承诺。
