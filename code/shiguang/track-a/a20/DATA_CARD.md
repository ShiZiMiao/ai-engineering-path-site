# A20 简历与项目讲述 测试夹具数据卡

> **性质**：静态 JSON **测试夹具/构造示例**，不是数据集、不是招聘材料/面试记录，**不进入案例圣经**；不新增案例数据事实，不用于招聘、面试、录用或就业结论。
> **口径**：条目六要素与量化四件套、STAR 四段、九类追问、示例时间窗均为**教学示例参数**，不是招聘标准、不是公司流程。

## 1. 生成与复跑

- 生成方式：无。`fixtures/` 为仓库内静态文件，只读，无 `GEN_SEED`、不在运行时生成。
- 复跑命令：`python main.py summary --fixtures fixtures`（在 `code/shiguang/track-a/a20` 目录执行）。
- 本目录夹具独立自持：不引用、不复制 A17/A18/A19 或 `track-b/b16` 任何夹具文件；前缀 `RB`/`ST` 与 b16 同义、分册分目录独立构造，`FQ` 为 A 册常见追问前缀。

## 2. 规模与字段

| 夹具 | 设定 |
|---|---|
| `contract.json` | 检查规则与示例参数：条目必需字段与四件套（`baseline`/`metric_definition`/`window`/`evidence`）、`role_basis` 三值、过度声称词与角色夸大词、STAR 四段与 `one_minute` 字段、九类追问类别、`example_params.window_days=7` |
| `resume_ok.json` / `resume_bad.json` | 正常条目 `RB0001`（`verified`，`independent`）、`RB0002`（`verified`，`on_existing_baseline`，负结果）、`RB0003`（`unverified`，`reproduce`，带 `unverified_note`）；坏夹具 `RB9001–RB9003` 构造缺基线、写百分比、角色夸大、本地写“上线系统”、缺范围/限制、缺口径/时间窗、证据文件缺失、未验证缺说明 |
| `star_ok.json` / `star_bad.json` | 正常 STAR `ST0001`（S/T/A/R + `result_conclusion` + `one_minute` 一致，`verified`）；坏夹具 `ST9001–ST9002` 构造缺 S/R、缺角色、缺证据、缺 `cannot_say`、1 分钟版与完整版结论冲突、角色夸大、本地写“上线系统”、证据文件缺失 |
| `followups_ok.json` / `followups_bad.json` | 正常追问 `FQ0001–FQ0005`（`answered`/`partial`/`unverified` 各若干，`unverified` 带说明）；坏夹具 `FQ9001–FQ9004` 构造缺 `bullet_ref`/答案、类别未知、`question_topic` 非法、两版类别与主题不一致（答非所问）、`unverified` 缺说明、证据文件缺失 |
| `artifacts/` | 7 个 Markdown 构造示例工件（README、评测报告、上线记录、数据卡、反馈线索、成本表、合规台账），每个标题与夹具里的锚点对应，专门供证据位置核对 |

## 3. 口径

- 条目：四件套必填；`role_basis` 合法；`role`/`result` 不含角色夸大词与过度声称词；`verified` 计入通过、`unverified` 记 `skip` 且必须有 `unverified_note`；区间/样本量只写在 `result`/`limitation` 自由文本，不因缺区间判 `fail`。
- STAR：S/T/A/R 四段与 `role`/`evidence`/`result_conclusion`/`can_say`/`cannot_say`/`unverified`/`one_minute` 齐全；`one_minute.result_conclusion` 与完整版一致；不检查 `learning`（夹具不出现该字段）。
- 追问：`category` 与 `question_topic` 属于契约九类且一致；`bullet_ref` 以 `RB` 开头；`answer`/`limitation`/`evidence` 齐全；`answered`/`partial` 计入通过、`unverified` 记 `skip` 且必须有 `unverified_note`。
- 证据：`evidence` 的 `artifact` 与 `locator` 必须指向 `artifacts/` 下真实文件与标题锚点（缺失记 `artifact_not_found`、`locator_not_found`）。
- 状态汇总：`fail` > `ok_with_skip` > `skip` > `ok`。

## 4. 不适用与边界

- 不是招聘材料、面试记录、薪资信息或录用结论，不写“已上线 / 已提升 / 已录用”。
- 不登记案例圣经、不改 `docs/case-shiguang.md`；`fixtures/` 全部是测试夹具，不是数据集；示例用独立构造项目名，不挂到已命名的 A 册项目上。
- 真实投递、ATS、面试流程与录用流程只入章末 L3 地图并标“未验证”。
