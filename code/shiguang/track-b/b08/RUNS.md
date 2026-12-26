# B8 运行记录

> 2026-12-25 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；numpy，CPU-only，离线；无 GPU/API/Docker/云）。合成风控夹具/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b08/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 17 passed、5 skipped（练习 TODO 默认 skipped） |
| `python main.py check` | 退出码 0；`status=pass`（图分量/团伙隔离/共同邻居/序列窗口等检查全过） |
| `python main.py scorecard` | 退出码 0；输出 WOE 评分卡与最高分账户解释（合成夹具） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 17 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 8` | 通过（8300 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/08-risk-anomaly-detection.html` 生成） |

修复记录：初稿 `scorecard` 把分数列表当字典用导致 `max()` 空/索引错，改为用 `scores` 字典；`data.py` `normal_indices` 用下标与字符串 `ring_accounts` 比较导致团伙账户混入正常事件流与设备对，改为 `_account_id(index)` 比较；删除未用变量与无效导出；清理 `metrics.__all__`；压缩正文至 8300。

## 字数与未验证

- `scripts/count_cjk.py book/track-b/08-risk-anomaly-detection.qmd`：终稿正文 **8300** 字（≤8300）。
- 未验证：真实决策引擎/图数据库/反作弊服务/业务效果（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装。
- 合成夹具读数不是风控效果结论；不进入案例圣经。
