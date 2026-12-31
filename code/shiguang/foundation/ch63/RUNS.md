# 第 63 章运行记录

> 2026-12-23 调度方已在本机（Windows 11，CPU）实跑读者侧命令与工程门；远端 CI 与 Quarto 本地 render 已通过。

## 读者侧（本地可跑）

```powershell
python selfcheck.py --demo
python selfcheck.py --interest A:5 --strength B:4 --tolerance C:2
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

2026-12-23 实测：

- `python selfcheck.py --demo`：输出 A 5 / B 4 / C 2，第一选择 A（5）、备选 B（4），风险维度耐受度（2 分，所选方向 C）。
- `python selfcheck.py --interest A:5 --strength B:4 --tolerance C:2`：结果同上。
- `pytest`：1 passed in 0.05s；`ruff check .` All checks passed；`ruff format --check .` 8 files already formatted；`python -m compileall -q .` exit 0。

## 作者/调度方

- `quarto render`（整书）：**2026-12-23 本地通过**（`book/_book/index.html` 生成）。
- 远端 CI `ch63.yml`：已存在并在 GitHub Actions 运行；最近含该章节的发布批次 CI 成功。
- Mermaid/SVG 浏览器视觉验证：本地站点页面可访问；按双主题查看（未在 macOS Safari 复核）。
- `review-record/chl27.md` 与 `CHECKLIST.md` 的历史状态保留原样，本轮只补实测回填。

## 未验证

- macOS：代码门已由 CI `macos-latest`（2026-12-23）通过 `pytest`/`ruff`/`format`/`compileall`；macOS 浏览器视觉检查未做（无 macOS 环境）；Linux 通过远端 CI 构建验证。
