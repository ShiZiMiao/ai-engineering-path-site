# B11 自检清单

> 构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 写作环境未执行命令；以下自检为静态阅读记录，工程门结果请读者或调度方复跑后回填自己的运行记录（作者记录的 `RUNS.md` 全为“未跑”，读者复跑请在自己副本里补，不需修改作者文件）。

## 裁决落实（五条）

- [x] 裁决 1：不动共享源（`body.qmd`、`wrapper-c.qmd`、公共 `fixtures/` 与生成章共享段保持原样）；wrapper 章末与 `b11/README.md` 各有一句消歧：“共享正文 §10 的 `c03` 薄封装是公共源中的同源示例，本章练习与代码以 `code/shiguang/track-b/b11/` 为准，命令按 `b11/README.md` 执行。” `b11/fixtures/release_b11.json` 的 `repro_manifest` 指向 `track-b/b11/fixtures/constructed_repro_manifest.json`，公共 `fixture_release.json` 未改。
- [x] 裁决 2：L1/L2 全程离线（标准库 + 夹具 + 本机 `127.0.0.1` 回环），不要求 Docker/服务器/云账号/域名/真实数据库；真实环境只放 §13 L3 地图并标“未验证、可跳过”；`fallback` 写 `skip` 原因且不算通过。
- [x] 裁决 3：`b11/` 含 `release_pipeline.py`（编排 + `--gate` 接公共 `evaluation` `gate` 并写发布清单副本）、`loopback_drill.py`（子进程复用公共 `mini_service.py`）、`practice.py`（4 个 TODO）、`fixtures/`、`tests/`、README/RUNS/CHECKLIST/review-record；不重造公共逻辑；退出码 0 仅 `ok`，1 `fail`/`ok_with_skip`/`skip`，2 参数/输入/公共模块缺失。
- [x] 裁决 4：不加 SVG、不创建 `book/track-b/assets/images/b11/`；§1 用文字场景 + 短清单；保留共享 body 的 2 张 Mermaid 图与 9 张表。
- [x] 裁决 5：wrapper §1 与必做 6 固定写“B 册没有既有 SQLite 降级存储，《存储上线路线》一节只做通用存储切换检查单演练，不连接真实数据库、不装 PostgreSQL”，不写“已完成迁移/已切换/已上线”；`fixtures/release_b11.json` 的 `storage_migration.rollback` 用通用措辞“保留旧存储并切回连接串（不连接真实数据库）”，不出现“旧 SQLite 文件”。

## 正文与结构

- [x] wrapper `book/common/docker-linux/wrapper-b.qmd`：YAML `crossref`、H1 `# Docker、Linux 与上线部署`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、共享标记恰好一对且中间只空行、章末 `## 本章练习与验收 {.unnumbered}`
- [x] 生成章 `book/track-b/11-docker-linux-deploy.qmd` 由 `scripts/build_track_common.py` 组装，共享段与 `body.qmd` 一致；未手改共享段
- [x] 概念簇沿用公共源 3 簇（C-DEP-1/2/3），wrapper 不另加；“这份工作的真实一天”不计簇、L3 不计簇
- [x] 正文不写内部案例编号、方向名、裸章号、手写图表号；基础册引用均带“基础册”前缀；正文与本表无“§N”指代
- [x] “这份工作的真实一天”只按名称回链 B2/B10 交付物，不写读数；下一章写《部署与推理优化》
- [x] 未改主 `book/_quarto.yml`、`book/common/docker-linux/body.qmd`、`wrapper-c.qmd`、公共 `fixtures/`、其他章、`published.txt`、`modules.json`
- [x] 未创建 `book/track-b/assets/images/b11/`，正文不引图片

## 代码与文档

- [x] `code/shiguang/track-b/b11/`：`release_pipeline.py`、`loopback_drill.py`、`practice.py`、`fixtures/`（`release_b11.json`、`release_b11_no_gate.json`、`release_b11_gate_skip.json`、`release_b11_bad.json`、`constructed_repro_manifest.json`）、`tests/test_b11.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`
- [x] 依赖：`requirements.txt` 只锁 `pytest==9.0.3`、`ruff==0.14.0`；不引入第三方运行时依赖
- [x] 公共包只读复用：六项检查走 `common/docker-linux/main.py`，回环演练走 `common/docker-linux/mini_service.py`，回归门禁走 `common/evaluation/main.py gate`；不复制、不改写公共包
- [x] 夹具副本均在 `b11/fixtures/` 并标“构造示例/测试夹具，不是数据集”；公共 `fixture_release.json` 原样

## 本机实跑（未跑，待调度方实跑）

- [ ] `python release_pipeline.py`、`--gate`、`--gate --candidate ...degraded`、缺陷代理/发布/缺失输入
- [ ] `python loopback_drill.py loopback` / `port-busy` / `fallback`
- [ ] `python -m pytest -q`（预期主测试通过、练习 4 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/build_track_common.py --check`、`scripts/check_track_common.py`
- [ ] `scripts/check_merged_numbering.py`
- [ ] `scripts/count_cjk.py book/track-b/11-docker-linux-deploy.qmd`（粗算约 8,200 字，以脚本为准）
- [ ] `quarto render book/track-b` 与 Mermaid 目检
- [ ] CI（`track-b.yml`）、发布配置（`_quarto-publish.yml`）与索引（`index.qmd`）待发布阶段；未实跑前标“未验证”
