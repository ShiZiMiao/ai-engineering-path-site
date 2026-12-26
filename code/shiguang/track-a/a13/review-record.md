# A13 AI 生成代码审查记录（review-record）

> 口径：AI 生成代码必须有人工核对记录；未运行项如实写“待调度方实跑”；离线检查不是平台真实读数、模型评测或真实 judge 结果。
> 构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。

## 1. 意图

在 A12 评测协议与回归门禁之后，用离线 CPU-only 的教学代码接上“上线前检查单与部署演练”：编排公共 `docker-linux` 六个检查、把 A12 的模型能力回归门禁接入发布门禁、用离线映射清单承接 A2 的 SQLite → PostgreSQL/pgvector 迁移（不连真实数据库、不声称切换完成）、本机回环服务演练，并留 4 个练习 TODO；不重复实现公共包，不做真实 Docker/VPS/HTTPS/CI/数据库。

## 2. 改动摘要

- 新增 `book/common/docker-linux/wrapper-a.qmd`：YAML `crossref`、H1 `# Docker、Linux 与上线部署`、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”（A2 RAG 服务 + A5 FastAPI + A9 联调 + A12 评测报告之后的一天，A 册有 A2 的 SQLite 存储、L2 写通用检查单 + A2 迁移映射、L3 可选真实演练）、共享标记与章末（必做 8 / 选做 3 / 挑战 3 / 验收 / 自检 / 用时 / 下一章问题）。零新增图。
- 生成章 `book/track-a/13-docker-linux-deploy.qmd`：按 `build_track_common.py` 的拼装规则由 wrapper-a + 公共 `body.qmd` 生成；共享段与 `body.qmd` 一致。
- 新增 `code/shiguang/track-a/a13/`：`deploy_pipeline.py`（编排公共六个检查 + `--gate` 接公共 `evaluation` `gate`）；`loopback_drill.py`（子进程起停公共 `mini_service.py`、`loopback`/`port-busy`/`fallback`）；`migration_map.py`（只读 A2 `store.py`/`config.json` 核对映射）；`practice.py`（4 个 TODO 含 `missing_migration_fields`）；`fixtures/`（`a2_migration_map.json`、`release_a13.json`、`release_a13_no_gate.json`、`release_a13_gate_skip.json`、`release_a13_bad.json`、`constructed_repro_manifest.json`、`README.md`）；`tests/test_a13.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- `book/common/modules.json`：仅把 `docker-linux.targets.a.pending` 由 `true` 改为 `false`。
- 预览挂载：按 A12 先例补 `book/track-a/_quarto.yml` 的 `chapters` 与 `.github/workflows/track-a.yml` 的依赖安装行与 `for d in ... a13` 离线循环；不动主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`index.qmd`、`published.txt`，不发布。

## 3. 我跑了什么

- 作者环境**未执行命令**：`deploy_pipeline.py`、`migration_map.py`、`loopback_drill.py`、`pytest`、`ruff check .`、`ruff format --check .`、`compileall`、`build_track_common.py --check`、`check_merged_numbering.py`、`quarto render`、`count_cjk.py` 均未运行，待调度方实跑；`RUNS.md` 未预填读数。
- 静态核对：wrapper 共享标记恰好一对、中间只有空行；生成章共享段与 `body.qmd` 逐字一致；wrapper 无内部案例编号/方向名/裸章号/手写图表号；未改 `body.qmd`、`wrapper-b/c`、公共夹具与公共代码。

## 4. 我查了什么（静态）

| 项 | 核对内容 |
|---|---|
| 裁决落实 | 六条裁决逐条落进 wrapper、README、CHECKLIST：存储选 B（L2 通用检查单 + 必做 7 合并 A2 迁移映射；L3 挑战 3 可选真实演练）、不改 A2、真实实例不进 L1/L2、A2 SQLite 现状写明、同源消歧句、A5/A6–A9 只点名 |
| A2 映射依据 | 只读 `a02/store.py`（`chunks` 8 列含 `vector BLOB`、`index_meta` `key/value`、`chunks_fts` `chunk_id UNINDEXED`/`tokens`、`array.array("d")` 打包、`chunk_count`）与 `a02/config.json`（`embed_dim=256`）；`a2_migration_map.json` 未照搬公共夹具的 `documents`/`chunks`/`embeddings` |
| 公共复用 | 六项检查走 `common/docker-linux/main.py`；回环走公共 `mini_service.py`/`health_check.py`；门禁走 `common/evaluation/main.py gate`；不复制公共检查逻辑 |
| 退出码/汇总 | `overall_status` 与 `exit_code_for` 沿用公共口径：0 仅 `ok`，1 `fail`/`ok_with_skip`/`skip`，2 `error`；回环 `pass`/`fail`/`skip`（skip 不算通过） |
| 门禁先红后绿 | `--gate` 默认 pass 写入发布清单副本后 release 通过；退化候选 fail 写入 → `regression_gate_status` 阻断；缺失候选 → error；缺字段/skip/缺陷副本阻断 |
| 边界与数据 | 不重跑 A2 评测、不改 A2 数据；不声称切换完成；不新增数据事实/ID/schema/seed；夹具声明齐全；不断言真实 Docker/PostgreSQL/VPS/HTTPS |
| 迁移映射校验 | `migration_map.py` 只读解析 A2 源码（正则取建表列、`array('d')`、`fts5`），再核对 JSON 的源表列/目标表/`vector(256)`/索引/扩展/迁移/备份/验证/回滚；不连接真实数据库 |

## 5. 发现与残余风险

- 作者环境未执行命令，残余风险：`ruff format` 可能微调换行；`pytest` 断言需实跑确认；`count_cjk.py` 实测值若超 8,300 需再压 wrapper（不改 `body.qmd`）；`deploy_pipeline.py` 复制自 B11 结构，默认 `storage` 改为 `fixtures/a2_migration_map.json`，需实跑确认公共 `storage` 契约与 A2 映射字段完全匹配（已静态对照 `contract.json` 的 `storage` 段）。
- `a2_migration_map.json` 是构造示例/测试夹具，不是 A2 数据或真实迁移结果；真实 PostgreSQL/pgvector 演练只在挑战 3，未验证。
- A2 措辞「A13 完成切换 / 待 A13 实做」已在评审小修中同步改为「A13 给离线迁移清单与 L3 可选实做（未验证）」；`a02/store.py` docstring 表名已对齐 `chunks`/`index_meta`/`chunks_fts`。
- 真实 Docker/VPS/HTTPS/CI/PostgreSQL/pgvector：只给地图，未运行、未验证。

## 6. 结论

改动口径已在 wrapper、生成章、a13 代码、夹具、测试与文档中对齐；作者环境未执行命令，工程门与 render 待调度方实跑并按实际回填 `RUNS.md`；在实跑通过前，不宣称“已通过工程门”。
