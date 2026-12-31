# 第 63 章 就业方向地图与选册

本目录是第 63 章的极小工具与模板：

- `selfcheck.py`：三分制自评**算分器**。三个维度（兴趣/优势/耐受度）各输入一次
  `方向:分数`（方向 A/B/C，分数 1–5），输出三方向合计、并列提示与 ≤2 分的风险维度。
- `DECISION.template.md`：一页方向决策记录模板。复制成 `DECISION.md` 后自己填写；`examples/DECISION.example.md` 与 `examples/TRIAL.example.md` 是填好的构造示例。
- `tests/test_selfcheck.py`：一条 pytest，覆盖合计、并列、风险维度与免责声明。
- `CHECKLIST.md`：读者侧检查与作者/调度方工程门（后者由调度方实跑）。

> **它不是决策器。** 输出只做汇总，不含“你应该选 X”；选册证据来自你的理由和试读。
> 运行时代码只用 Python 3.12 标准库，不联网、不调用模型、不需要 API key。

## 安装（Windows PowerShell）

```powershell
cd code/shiguang/foundation/ch63
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不是 3.12 时用 `py -3.12 -m venv .venv`；激活失败时，把下面命令里的 `python`
换成 `.venv\Scripts\python.exe`。macOS/Linux 用 `python3.12 -m venv .venv` 与
`source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 跑一个构造示例

```powershell
python selfcheck.py --demo
```

预期输出：

```text
三分制自评（构造示例，不是建议）

维度：方向（像的程度）
兴趣：A（5）
优势：B（4）
耐受度：C（2）

方向合计：A 5 / B 4 / C 2
第一选择：A（5）；备选：B（4）
风险维度：耐受度（2 分，所选方向 C）
提示：分数只用于排序，不是能力分；请写理由，并试读 A1/B1/C（C 先 C0→C1）。
```

`--demo` 是构造示例，不是建议。填自己的三行：

```powershell
python selfcheck.py --interest A:5 --strength B:4 --tolerance C:2
```

方向只收 A/B/C，分数只收 1–5；格式错、方向错、分数越界会给提示。
两个方向同分时输出“并列：两本各试读第 1 章”；三个方向同分时输出“三本各试读第 1 章”，时间不够再自己选两本并写理由。

## 工程门

```powershell
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

`README` 不只给命令，也说明边界：本目录没有网络、没有密钥、没有模型；
`DECISION.md` 由读者本地保存，仓库只给模板。

## 怎么用模板

1. 复制 `DECISION.template.md` 为 `DECISION.md`；
2. 先写“证据盘点”和“我不能说什么”，再填三分制自评；
3. 写第一选择/备选（两项同分写两本，三项同分写三本）、标准试读章、30 天计划、复评点；
4. 试读后回来改一次；不要一次定终身。

## 未验证

- `pytest`/`ruff`/`compileall` 是否通过，以本机实跑为准；本会话未跑就写“未跑”。
- 3.12 以外的 Python 不保证；Windows 是主线，macOS/Linux 未实跑。
