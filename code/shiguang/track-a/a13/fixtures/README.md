# A13 夹具说明（构造示例/测试夹具，不是数据集）

本目录所有文件都是**构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经**。
不新增数据登记条目、不新增 seed、不复用 A1/A2/A3 读数；占位域名用 `.invalid`，密钥样式字符串为 `sk-fixture...` 构造值。

| 文件 | 内容 | 用途 |
|---|---|---|
| `a2_migration_map.json` | A2 SQLite → PostgreSQL/pgvector 迁移映射检查单（构造示例）：源表 `chunks`/`index_meta`/`chunks_fts` → 目标表 `a2_chunks`/`a2_index_meta`/`a2_chunk_tokens`，`embedding vector(256)`，连接引用、迁移 up/down、扩展、索引、备份、验证、回滚 | 公共 `storage --plan` 与 `migration_map.py` 校验 |
| `release_a13.json` | A13 发布清单副本（构造示例）：`repro_manifest` 指向本目录构造清单，`health_check.path=/healthz`，存储迁移段为 A2 映射 | `deploy_pipeline.py` 默认发布清单 |
| `release_a13_no_gate.json` | 故意缺 `regression_gate_status` | 发布门禁阻断路径 |
| `release_a13_gate_skip.json` | `regression_gate_status="skip"` | 发布门禁阻断路径（未确认不等于通过） |
| `release_a13_bad.json` | `latest`、密钥样式值、缺日志字段、门禁 `fail`、回滚版本与当前相同 | 发布门禁多阻断路径 |
| `constructed_repro_manifest.json` | 构造复现清单（8 个顶层字段） | 发布清单的 `repro_manifest` 引用 |

- 以上文件都不写入 `summary.json`，不作为验收 gold；正文与 README 不预填其运行读数。
- 公共模块 `code/shiguang/common/docker-linux/fixtures/` 与 `code/shiguang/common/evaluation/fixtures/` 同样是测试夹具，不是数据集。
