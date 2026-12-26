# B11 AI 代码审查记录（review record）

> 构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 本文件是作者写作时的审查记录；读者复跑后请在自己的副本里记录实跑结果，不需要修改本文件。写作环境未执行命令；以下为静态审查记录，工程门结果请调度方复跑后回填 `RUNS.md`。

## 意图

- 为方向 B 第 11 章（B11）《Docker、Linux 与上线部署》提供一套可离线复跑的最小教学代码：编排公共 docker-linux 六个检查、把 B2 模型能力回归门禁接入发布门禁、本机回环服务演练、练习与测试。
- 守住边界：不重造公共检查逻辑，不做真实 Docker/VPS/HTTPS/CI/数据库；不动共享正文与公共夹具；B 册无既有 SQLite 降级存储，只做通用存储切换检查单演练。

## 改动（审查范围）

- `book/common/docker-linux/wrapper-b.qmd`（B 册 wrapper：章首、§1 真实一天、章末练习/验收）
- `book/track-b/11-docker-linux-deploy.qmd`（由 `scripts/build_track_common.py` 组装生成）
- `code/shiguang/track-b/b11/`：`release_pipeline.py`、`loopback_drill.py`、`practice.py`、`fixtures/release_b11.json`、`fixtures/release_b11_bad.json`、`fixtures/constructed_repro_manifest.json`、`tests/test_b11.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、本文件、`requirements.txt`、`pyproject.toml`、`.gitignore`

## 我跑了什么

- **未跑任何命令**：写作环境无法执行 python/pytest/ruff/quarto；`RUNS.md` 中相应行均标“未跑”。
- 仅做只读文本检查：确认 `wrapper-b.qmd` 恰好一对共享标记、中间只空行；生成章共享段与 `body.qmd` 逐字一致；公共 `fixture_release.json`、`body.qmd`、`wrapper-c.qmd` 未被修改；`fixtures/release_b11.json` 的 `repro_manifest` 指向 b11 构造清单；粗算正文 CJK 约 8,200（共享约 6,140 + §1 约 520 + 章末约 1,550），以 `count_cjk.py` 为准。

## 我查了什么

| 项 | 检查内容 | 结论 |
|---|---|---|
| 共享源边界 | 未改 `body.qmd`、`wrapper-c.qmd`、公共 `fixtures/`、生成章共享段；消歧句在 wrapper 章末与 README | 通过（静态） |
| 公共复用 | 六项检查走 `common/docker-linux/main.py`；回环走公共 `mini_service.py`；门禁走 `common/evaluation/main.py gate` | 通过（静态） |
| 退出码/汇总 | `overall_status` 与 `exit_code_for` 沿用公共口径：0 仅 `ok`，1 `fail`/`ok_with_skip`/`skip`，2 `error` | 通过（静态；待实跑） |
| 门禁先红后绿 | `--gate` 默认 pass 接入 → release 通过；退化候选 fail 写出 → `regression_gate_status` 阻断；缺失候选 → error | 通过（静态；待实跑） |
| 相对路径 | 命令行路径按调用者 cwd 解析；`fixtures/release_b11.json` 可从 b11 目录解析 | 通过（静态；待实跑） |
| 回环演练 | 子进程启动/停机/端口占用/权限拒绝 `skip`/夹具兜底 `skip` 不算通过 | 通过（静态；待实跑） |
| 夹具声明 | 三处 `fixtures/` 标“构造示例/测试夹具，不是数据集” | 通过（静态） |
| 存储措辞 | “B 册没有既有 SQLite 降级存储，§9 只做通用存储切换检查单演练，不连接真实数据库、不装 PostgreSQL”出现在 wrapper §1 与必做 6 | 通过（静态） |
| 工程门 | pytest/ruff/format/compileall/quarto | 未跑（未验证） |

## 发现

- 无（静态阅读未发现阻塞问题）；待实跑确认 pytest/ruff/format、`common` 导入与回环子进程行为。

## 结论

- 可进入调度方实跑与双审；L1/L2 离线路径完整，L3 真实环境仅地图并标未验证。

## 残余风险

- 实跑环境若禁止监听 `127.0.0.1`，回环用例会 `skip`（按约定不算通过）。
- `release_pipeline.py` 依赖公共模块 `common/evaluation` 的 `main.py gate` 输出带 `status` 字段；若公共接口变更需同步。
- 共享正文 §10 的 `c03` 示例文本仍在 B11 生成章中，已用消歧句说明；共享源中性化留后续公共源变更。
