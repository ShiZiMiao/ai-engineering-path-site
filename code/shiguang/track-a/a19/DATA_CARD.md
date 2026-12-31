# A19 上线、复盘与作品集 测试夹具数据卡

> **性质**：静态 JSON **测试夹具/构造示例**，不是数据集、不是平台上线记录/用户反馈/招聘材料，**不进入案例圣经**；不新增案例数据事实，不用于生产选型、上线结论、招聘结论或就业结论。
> **口径**：上线清单六类、复盘三件事、行动项字段、四入口 `slot`、示例窗口/期限均为**教学示例参数**，不是平台流程、不是招聘标准。

## 1. 生成与复跑

- 生成方式：无。`fixtures/` 为仓库内静态文件，只读，无 `GEN_SEED`、不在运行时生成。
- 复跑命令：`python main.py summary --fixtures fixtures`（在 `code/shiguang/track-a/a19` 目录执行）。
- 本目录夹具独立自持：不引用、不复制 A17/A18 或其他章夹具文件；字段命名可对照但文件互不共用。

## 2. 规模与字段

| 夹具 | 设定 |
|---|---|
| `contract.json` | 检查规则与示例参数：清单六类（`data`/`evaluation`/`release_gate`/`deploy_rollback`/`monitoring`/`compliance`）、状态枚举、四入口 `slot`、六段项目故事字段、`example_params.window_days=7`、`due_max_days=14` |
| `launch_plan_ok.json` / `launch_plan_bad.json` | 上线清单 `LK0001–LK0007`（正常，6 类齐全，1 项 `deploy_rollback` 演练项）；坏夹具 `LK9001–LK9004` 构造 `done` 无证据、缺负责人、未知类别、`pending`、`na` 无原因；正常夹具的 `evidence` 指向 `artifacts/*.md#锚点` |
| `retro_ok.json` / `retro_bad.json` | 复盘记录 `RR0001` 与 2 条行动项（`closed` 与 `in_progress`）；坏夹具 `RR9` 缺限制/下一步，行动项缺 `owner`/`due`/`verification`、`closed` 无验证 |
| `claims_ok.json` / `claims_bad.json` | 结论 `EC0001`（`supported`）、`EC0002`（`partial`）、`EC0003`（`unverified`）；坏夹具 `EC9001–EC9003` 构造缺证据、缺 `limitation`、缺 `cannot_say`、缺字段位置、`unverified` 缺说明 |
| `portfolio_ok.json` / `portfolio_bad.json` | 四入口 `repo`/`report`/`article`/`demo` + `project_story` 六段与边界三栏（`project_id=PS-OK`；六段是带工件引用的构造示例，不是真实项目故事）；坏夹具缺 `article`、`repo` 缺 `run_steps`、`report` 缺 `evidence`、故事缺 `approach_tradeoff` 与 `unverified` |

## 3. 口径

- 清单项：`done` 必须有 `evidence`；`na` 必须有 `reason` 并记 `skip`；`pending` 记为 `pending_not_closed`。六类必须齐全。
- 复盘：只留 `conclusion`/`limitation`/`next_step`；行动项 `owner`/`due`/`verification`/`status`，`closed` 必须有验证。
- 结论：`evidence`（工件+字段位置）非空，且 `artifacts/` 下文件与 `#锚点` 必须真实存在（缺失记 `artifact_not_found`、`locator_not_found`）；`limitation`、`can_say`、`cannot_say` 非空；`supported`/`partial` 计入通过，`unverified` 记 `skip` 且必须有 `unverified_note`。
- 作品集：四个固定 `slot` 齐全，缺入口记 `missing_slot`；`path` 与 `evidence` 指向的文件必须存在（缺失记 `path_not_found`/`artifact_not_found`）；`repo`/`demo` 的 `run_steps` 写本地可运行步骤或说明；项目故事六段与边界三栏齐全。
- `artifacts/`：10 个 Markdown 构造示例工件（README、数据卡、评测报告、发布记录、回滚计划、监控、合规台账、反馈汇总、上线记录、复盘），每个标题与夹具里的 `#锚点` 对应，专门供证据位置核对。
- 状态汇总：`fail` > `ok_with_skip` > `skip` > `ok`。

## 4. 不适用与边界

- 不是平台真实上线记录、用户反馈、招聘材料或薪资信息，不写“已上线 / 已提升 / 已录用”。
- 不登记案例圣经、不改 `docs/case-shiguang.md`；`fixtures/` 全部是测试夹具，不是数据集。
- 真实代码托管、站点发布、在线演示、云服务器、在线评测/模拟面试、招聘平台只入章末 L3 地图并标“未验证”。
