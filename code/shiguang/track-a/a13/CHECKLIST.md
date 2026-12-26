# A13 自检清单

> 构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 写作环境未执行命令；以下自检为静态阅读记录，工程门结果请读者或调度方复跑后回填自己的运行记录（作者记录的 `RUNS.md` 未预填读数，读者复跑请在自己副本里补，不需修改作者文件）。

## 裁决落实（六条）

- [x] 裁决 1：存储切换选 B。L2 沿用公共 `storage` 通用五步检查单，章末必做第 7 条同条合并「A2 专项迁移映射清单」（按 `a02/store.py` 与 `config.json` 实际 schema：`chunks`/`index_meta`/`chunks_fts`、`vector` BLOB `array('d')`、`embed_dim=256` → `a2_chunks`/`a2_index_meta`/`a2_chunk_tokens`、`embedding vector(256)`、索引、扩展、up/down、备份、验证、回滚）；离线、不连真实数据库、不装 PostgreSQL、不引入驱动、不声称切换完成；真实 PostgreSQL/pgvector 迁移演练只在挑战 3 作 L3 可选（标未验证、可跳过、不纳入统一验收）；存储不拆成两条必做；`migration_map.py` 与 `fixtures/a2_migration_map.json` 落此条。
- [x] 裁决 2：A2 措辞清理已在本轮评审小修中完成（A2 正文已改为「A13 给离线迁移清单与 L3 可选实做（未验证）」；A2 `store.py` docstring 与 README 对齐实际表名）；A13 自身不写「已完成切换 / 已迁移 / 已上线」。
- [x] 裁决 3：L1/L2 一律离线静态检查 + 可选本机回环（`fallback` 写 `skip`、不算通过）；真实 Docker/Linux 服务器/VPS/域名/HTTPS/CI/PostgreSQL 只放共享正文 L3 地图与挑战 3，标未验证、可跳过、不进统一验收；Docker/PostgreSQL/VPS/HTTPS 不写成 L1/L2 硬门槛。
- [x] 裁决 4：章首「数据与边界」与 §1 写明 A 册上游是 A2 SQLite 库、A5 FastAPI 服务、A9 联调、A12 评测报告；A13 给出离线迁移映射与 L3 可选实做；不照抄 B11/C3 的「本册没有 SQLite 降级存储」；不重跑 A2 评测、不改 A2 数据与读数；存储迁移归 C-DEP-3，不另立第四概念簇。
- [x] 裁决 5：章末开头写同源示例消歧句（共享正文提到的 `track-c/c03/` 是同源示例，本章以 `code/shiguang/track-a/a13/` 为准）；未改公共 `body.qmd`。
- [x] 裁决 6：A5/A6–A9 的构建、打包、静态部署、CDN 与浏览器兼容矩阵只在 §1 与章末选做/边界按名称点名，真实环境指向共享正文 L3 地图；L1/L2 不新增实做，不增概念簇或章节。

## 正文与结构

- [x] wrapper `book/common/docker-linux/wrapper-a.qmd`：YAML `crossref`、H1 `# Docker、Linux 与上线部署`（无章号）、轻量章首 + 折叠「本章怎么读」、§1「这份工作的真实一天」、共享标记恰好一对且中间只空行、章末 `## 本章练习与验收 {.unnumbered}`
- [x] 生成章 `book/track-a/13-docker-linux-deploy.qmd` 按 `scripts/build_track_common.py` 的拼装规则由 wrapper-a + 公共 `body.qmd` 生成；共享段与 `body.qmd` 一致，未改 `body.qmd`、`wrapper-b/c` 与公共夹具
- [x] 概念簇沿用公共源 3 簇（C-DEP-1/2/3），wrapper 不另加；「这份工作的真实一天」不计簇；L3 不计簇
- [x] 正文不写内部案例编号、方向名、裸章号、手写图表号；基础册引用均带「基础册」前缀；零新增 SVG、不建 `book/track-a/assets/images/a13/`
- [x] 「这份工作的真实一天」只按名称回链 A2/A5/A9/A12 交付物，不写读数；下一章写 A14《部署与推理优化》
- [x] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`book/track-a/index.qmd`、`published.txt`、`docs/case-shiguang.md`；未改 A1–A12 与 A2 代码/数据

## 代码与文档

- [x] `code/shiguang/track-a/a13/`：`deploy_pipeline.py`（编排 + `--gate` 接公共 `evaluation` `gate` 并写发布清单副本）、`loopback_drill.py`（子进程复用公共 `mini_service.py`）、`migration_map.py`（只读 A2 源码核对映射）、`practice.py`（4 个 TODO，含 `missing_migration_fields`）、`fixtures/`（`a2_migration_map.json`、`release_a13.json`、`release_a13_no_gate.json`、`release_a13_gate_skip.json`、`release_a13_bad.json`、`constructed_repro_manifest.json`、`README.md`）、`tests/test_a13.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`
- [x] 依赖：`requirements.txt` 只锁 `pytest`、`ruff`；不引入第三方运行时依赖与数据库驱动
- [x] 公共包只读复用：六项检查走 `common/docker-linux/main.py`，回环演练走 `common/docker-linux/mini_service.py`，回归门禁走 `common/evaluation/main.py gate`；不复制、不改写公共包
- [x] 夹具副本均在 `a13/fixtures/` 并标「构造示例/测试夹具，不是数据集」；公共 `fixture_release.json` 与 `fixture_storage_plan.json` 未改；`a2_migration_map.json` 源表为 A2 实际表名、不照搬 `documents/chunks/embeddings`
- [x] 预览挂载：`book/common/modules.json` 的 `docker-linux.targets.a.pending` 改 `false`；`book/track-a/_quarto.yml` 的 `chapters` 加入 `13-docker-linux-deploy.qmd`，`.github/workflows/track-a.yml` 的依赖安装行与 `for d in ... a13` 离线循环按 A12 先例补上；未动 `_quarto-publish.yml`、`book/track-a/index.qmd`、主 `book/_quarto.yml`、`published.txt`

## 本机实跑（未跑，待调度方实跑）

- [ ] `python deploy_pipeline.py`、`--gate`、`--gate --candidate ...degraded`、缺陷代理/发布/缺失输入
- [ ] `python migration_map.py`
- [ ] `python loopback_drill.py loopback` / `port-busy` / `fallback`
- [ ] `python -m pytest -q`（预期主测试通过、练习 4 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] 公共包 `python main.py storage --plan ..\..\track-a\a13\fixtures\a2_migration_map.json`
- [ ] `scripts/build_track_common.py --check`、`scripts/check_track_common.py`
- [ ] `scripts/check_merged_numbering.py`
- [ ] `scripts/count_cjk.py book/track-a/13-docker-linux-deploy.qmd`（粗算约 8,300 上下，以脚本为准）
- [ ] `quarto render book/track-a` 与 Mermaid 目检
- [ ] CI（`track-a.yml`）未实跑前标「未验证」

## 未验证 / 已知项

- 远端 CI、macOS/Linux、干净环境重装：未验证。
- 真实 Docker/VPS/HTTPS/CI/PostgreSQL/pgvector：只给 L3 地图与可选挑战，未运行/未验证。
- **A2 已同步**：评审小修已清理 A2 的「A13 完成切换 / 待 A13 实做」，并把 `a02/store.py` docstring 的 `documents / chunks / chunk_vectors` 改为实际表名 `chunks`/`index_meta`/`chunks_fts`。
- **公共源已知项**：共享 `body.qmd` 提到 C3 薄封装（`track-c/c03/`），已按 B11 先例在 A13 wrapper 章末与 README 写同源示例消歧，不改 body。
- 本会话作者环境未执行命令；`pytest`/`ruff`/`format`/`compileall`/`check_merged_numbering.py`/`quarto render`/`count_cjk.py` 均待调度方实跑、按实际回填 `RUNS.md`。
