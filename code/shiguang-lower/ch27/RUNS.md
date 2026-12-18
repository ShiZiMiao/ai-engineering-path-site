# 第 27 章运行记录

> 记录实际跑过的命令与结果；没跑就写“待调度方实跑”，不用“已验证”掩盖。

## 读者侧（本地可跑）

```powershell
python selfcheck.py --demo
python selfcheck.py --interest A:5 --strength B:4 --tolerance C:2
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

本会话未跑；读者可自行运行，输出应与 `README.md` 和正文 §4 一致。

## 作者/调度方

- `quarto render`（整书）：**待调度方实跑**。
- 远端 CI `chl27.yml`：**待调度方实跑**。
- Mermaid/SVG 浏览器视觉验证：**待调度方实跑**。
- `review-record/chl27.md` 与 `CHECKLIST.md` 的“未跑/待实跑”状态复核。

## 本会话

- 文件创建/修改：`selfcheck.py`、`tests/test_selfcheck.py`、`README.md`、`DECISION.template.md`、
  `requirements.txt`、`pyproject.toml`、`RUNS.md`、`CHECKLIST.md`。
- 命令执行：读者侧 `python selfcheck.py --demo`、`pytest`、`ruff`、`compileall` 可自行运行，
  本会话未跑；作者侧 `quarto render` 与 CI **待调度方实跑**（本会话执行层拒绝）。

## 未验证

- 代码语法、格式、测试、CLI 输出：读者侧未跑/读者可自行运行；作者侧 `quarto`/CI **待调度方实跑**。
- `quarto render` 整书**待调度方实跑**；Mermaid/SVG 未做浏览器视觉验证。
- macOS/Linux 与远端 CI 未验证。
