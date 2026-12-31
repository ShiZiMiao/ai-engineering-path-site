# A17 产品化：发布助手（离线教学代码）

本目录是 A17 的教学代码：在 A5/A9/A12/A13/A15/A16 交付物之上，离线演示**发布助手产品闭环**——对象存储适配器与预签名上传、上传校验与元数据清理、助手流程与人工决策、角色/对象归属/职责分离与哈希链审计、版本变更发布门、确定性分桶灰度、护栏与回滚、即时反馈口径，以及配套离线检查脚本 `main.py` 与可离线运行的 pytest。

> **数据声明**：`data/` 是 `data.py` 运行时生成的合成教学集（60 条草案 + 60 张合成图，`gen_seed=3021`、`split_seed=3022`、36/12/12、`license=教学示例`、`source=synthetic`）；`risk_flags` 四个枚举（`low_quality_image`/`attr_mismatch`/`price_outlier`/`suspicious_title`）与 `price_suggestion` 整数元构造值是**教学夹具枚举/构造值，不是平台规则、不用于评测**；`fixtures/` 全部是**测试夹具，不是数据集**；配额、保留期、阈值与灰度比例为**示例参数**，不是平台规则、SLO 或发布决定。
> 运行时代码只用 Python 3.12 标准库；**不调用真实对象存储/OCR/VLM/LLM/审核/监控/特性开关服务、不联网、不用 GPU、不需要 Docker 或云账号**；不 import、不调用、不重跑 A12–A16 目录与脚本；发布门只读发布清单夹具字段。
> 输出的是**阻断原因列表与工程证据，不是“合规通过/允许上线”**；`skip`/`pending_confirmation`/缺失/未知都阻断；最终发布仍需人工审批与部署侧发布门。

## 0. 只读与边界

- 不改 A1–A16、公共模块、公共夹具、`docs/case-shiguang.md`；不新增数据事实、ID、schema、seed、切分或 gold；不写平台真实图片/商品/价格/品牌。
- 不重讲 A4 护栏、A5 鉴权、A9 multipart 解析、A10 路由缓存、A11 数据管道、A12 评测方法、A13 镜像/反代/CI、A14 推理优化、A15 监控/门禁实现、A16 许可/标识/风险/事故/复核；不展开 A18 的埋点/反馈闭环/看板/分阶段灰度（A/B 实验设计回链基础册第 25 章与 B9/B10）。
- 真实对象存储/CDN、病毒扫描引擎、图片压缩、OCR/VLM/LLM API、特性开关平台、监控告警、真实部署属 L3 地图，**未验证、不纳入统一验收**。
- 演示密钥只从环境变量 `A17_SIGNING_KEY` 读取，未设置时用占位串；`.env.example` 只有占位值，真实密钥不入库。
- 本目录不建 `fixtures` 之外的数据；运行副本写 `out/`（已在 `.gitignore` 中忽略，不提交、不发布）；`data/` 由 `python main.py data` 运行时生成，同样不提交。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-a/a17
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库；首次装 `pytest`/`ruff` 要联网一次，装完后 L1/L2 命令全部离线运行。

## 2. 命令链与预期输出

在 `code/shiguang/track-a/a17` 目录执行：

```powershell
python main.py data
python main.py cases
python main.py run
python main.py defects
python main.py release
python main.py release --manifest fixtures/release_bad_regression.json
python main.py release --rollback
python main.py check
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

| 命令 | 预期（复跑以实际输出为准，本机读数不预填） |
|---|---|
| `python main.py data` | 生成 `data/drafts.jsonl`（60 条）、`data/summary.json`（`gen_seed=3021`、`split_seed=3022`、`draft_split` 36/12/12、`license=教学示例`、`source=synthetic`）与 `data/images/PA0001.png`–`PA0060.png`；退出 0 |
| `python main.py cases` | 逐条跑 `fixtures/upload_cases.json`（1 条正常 + 9 条违规码，共 10 条）与 `fixtures/approval_cases.json`（2 条 `allowed` + 1 条 `needs_review` + 3 条 `denied`，共 6 条），打印 `expected`/`actual`/`matched`；全部一致 `status="ok"`、退出 0，有不一致 `status="fail"`、退出 1 |
| `python main.py run` | 读 `data/` 跑一遍教学草案流转、写 `out/run/audit.jsonl`（2 条哈希链记录）并校验、读 `fixtures/release_ok.json` + `fixtures/gray_observations.json` 跑发布门；正常 `status="ok"`、`audit_chain_ok=true`、`release_gate.status="ok"`、退出 0；未先跑 `data` 则 `status="error"`、退出 2 |
| `python main.py defects` | 复制 6 个缺陷清单到 `out/defects/` 并逐个校验；6 个都按预期阻断 → `status="fail"`、`all_blocked_as_expected=true`、退出 1（先红）；有缺陷没拦住 → `status="error"`、退出 2 |
| `python main.py release` | 读 `fixtures/release_ok.json`：`status="ok"`、`blockers=[]`、退出 0（可进入灰度，仍需人工审批与部署侧发布门） |
| `python main.py release --manifest fixtures/release_bad_regression.json` | `status="fail"`、`blockers=["regression_gate_not_pass"]`、退出 1；其余 `release_bad_compliance.json`/`release_bad_missing_pointer.json`/`release_bad_no_approval.json`/`release_bad_no_rollback.json`/`release_bad_same_approver.json` 分别阻断在 `compliance_not_ready`/`missing_version_pointers`/`missing_approval`/`missing_rollback_plan`/`same_approver` |
| `python main.py release --rollback` | 先按清单走到发布门，再写 `out/release/active_version.json`（含 `active_version`、`previous_active`、`reason`、`event`），活动版本从 `a17-v0.2` 回退到 `a17-v0.1`；同时向 `out/release/audit.jsonl` 追加一条 `action="rollback"` 的审计记录（带 `request_id`/`trace_id`）并校验哈希链，输出含 `audit_appended=true`、`audit_chain_ok`；若已有 `audit.jsonl` 哈希链校验失败，`status="fail"`、退出 1；清单无回滚目标时 `status="fail"`、退出 1 |
| `python main.py check` | 离线检查逐项 `[PASS]`/`[FAIL]`，最后 `check 汇总：N/N 通过`；不是模型评测、安全审计或合规结论 |
| `python -m pytest -q` | `practice.py` 4 个 TODO 未实现时 `tests/test_practice.py` 4 条 `skipped` 属正常，不是环境问题；未先生成 `data/` 时 `tests/test_a17.py::test_repo_data_matches_generator` 还会多 1 条 skip（共 5 条），先跑 `python main.py data` 后为 4 条 |
| `python -m ruff check .` / `--format --check .` / `python -m compileall -q .` | 工程门；读数以本机实跑为准，见 `RUNS.md` |

改完 `out/defects/` 副本后单类重跑看先红后绿，例如把 `out/defects/release_bad_regression.json` 的 `regression_gate_status` 改回 `"pass"` 后：

```powershell
python main.py release --manifest out/defects/release_bad_regression.json
```

> 退出码：`0` 仅当 `status="ok"`；`1` 任一 `fail`/`skip`/`ok_with_skip`/阻断（缺陷按预期被阻断也是 `fail`）；`2` 参数、输入或契约错误（`status="error"`）。发布门不输出“合规通过/允许上线”。

## 3. 文件与模块

```text
a17/
├── data.py            # 教学集生成：60 草案 + 60 合成 PNG；gen_seed=3021、split_seed=3022
├── object_store.py    # 离线对象存储：魔数、文件名、元数据清理、预签名、配额/保留期/扫描、LocalBucket
├── assistant.py       # 助手流程：草案校验、状态、转审、卖家决策、即时反馈指标
├── permissions.py     # 四类角色、对象归属、审批/职责分离、哈希链审计日志
├── release_gate.py    # 发布门（只读清单字段）、确定性分桶灰度、护栏、回滚
├── main.py            # CLI：data / cases / run / defects / release / check
├── practice.py        # 4 个 TODO，默认 skip
├── fixtures/          # 上传、审批、灰度、发布清单、反馈事件测试夹具
├── tests/             # test_a17.py（软件测试）、test_practice.py（4 条练习断言）
├── README.md / RUNS.md / CHECKLIST.md / DATA_CARD.md / review-record.md
├── requirements.txt / pyproject.toml / .gitignore / .env.example
```

## 4. 练习 TODO

`practice.py` 四个函数：`upload_violations`（上传 meta + policy → 违规码列表）、`publish_decision`（草案 + actor + approval → `allowed`/`needs_review`/`denied` 与原因）、`verify_audit_chain`（记录列表 → `(ok, first_bad_seq)`）、`release_blockers`（发布清单 → 阻断原因列表）。输入输出约定见 docstring，与 `object_store.py`、`permissions.py`、`release_gate.py` 口径同源；实现后 `pytest` 断言自动生效。`pytest` 里的 4 条 skipped 来自这四个未实现的 TODO，属正常现象，不是环境问题。

工程门跑完后，把命令、结果、未验证项与日期记到你自己的 `out/my-runs.md` 或 `review-record.md` 的副本里，**不要改仓库里的 `RUNS.md` 或 `review-record.md`**。

## 5. 边界与未验证项

- 不重讲基础册第 13/15/33/34/35/36/56/58/60/62 章同层；不展开 A4/A5/A9/A11–A16/A18 的实现；A11–A16 的公共模块与夹具不在本章修改、不重复。
- L1/L2 离线、CPU-only、无 GPU/API key/Docker/云账号；分片/断点续传、真实病毒扫描引擎、图片压缩、CDN 只给边界与 L3 地图，分片留挑战题。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实对象存储/第三方 API/真实部署/监控平台。实际输出以本机复跑为准。
- 写作时主流做法：文件上传走对象存储与短时预签名 URL，服务端校验类型/大小/魔数/校验和并清理图片元数据，配合配额、保留期与扫描状态门控；高风险建议进入人工审批并保留职责分离与不可篡改审计；版本变更按版本指针、回归门、合规记录与回滚计划走发布门，小流量灰度并看护栏，异常回滚版本指针；反馈用采纳/编辑/拒绝/转审等事件口径，不把构造数据当业务结论；工具输出不是法律意见或合规结论；真实对象存储、第三方 API、特性开关与监控平台 2–3 年一变，请查最新官方文档：S3 Presigned URLs <https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html>、GCS Signed URLs <https://cloud.google.com/storage/docs/access-control/signed-urls>、Azure Storage SAS <https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview>、ClamAV <https://docs.clamav.net/>、OpenFeature <https://openfeature.dev/docs/reference/intro>、OpenTelemetry <https://opentelemetry.io/docs/>、OWASP Authorization Cheat Sheet <https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html>、OWASP Logging Cheat Sheet <https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html>。
