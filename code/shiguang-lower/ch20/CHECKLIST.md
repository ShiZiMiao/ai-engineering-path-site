# CHECKLIST：第 20 章 P3 图片理解

> 状态：**主编审核与读者试读通过；内容冻结。** 工程门（ruff/format/compileall/pytest/quarto/CI）本会话未执行；
> 3-seed、seller CI/一致性为遗留项；未跑项标“未验证”，不写成“已通过”。

## 字数与结构

- 正文 CJK（不含章首，含章末块）：约 8,263（`grep -o '[一-龥]'`，行 28 起）。
- 全文 CJK：约 9,109。
- 分节 CJK：§1 950、§2 806、§3 1,065、§4 936、§5 1,088、§6 1,309、§7 859、章末 1,250；均在 600–1,400。
- 7 个编号 H2 + 1 个 unnumbered 章末块。
- 1 张 Mermaid（图 20.1）+ 4 组 light/dark SVG（图 20.2–20.5）。
- 表 20.1–20.8；编号连续。
- 代码：`code/shiguang-lower/ch20/`（10 个模块 + 5 个测试 + 配置 + 卡片 + CI）。

## G1 结构

| 项 | 状态 | 说明 |
|---|---|---|
| 路径/H1 | 纸面通过 | `book/foundation-lower/20-p3-image-understanding.qmd`；`# 第 20 章 P3 图片理解 {.unnumbered}` |
| 前置/节级目录 | 纸面通过 | 第 6/11/14 章硬前置；第 19 章软前置；7 节 + 章末 |
| 图表号 | 纸面通过 | fig-20-1..20-5；tbl-20-1..20-8 |
| `_quarto.yml` | 已加 | 第 19 章后 |
| 发布清单 | 未加 | 未进 `_quarto-publish.yml`/`published.txt` |
| 跨章引用 | 纸面通过 | 第 6/19 章对第 20 章的引用在范围内；未改其他章 |

## G2 代码

| 项 | 状态 | 说明 |
|---|---|---|
| 数据计数 | 待调度方实跑（设计值确定） | 300/120/60×3+60×2/72-24-24/180-60-60/40 item/100 图 |
| 同一 item 不跨 split | 待调度方实跑（代码有 assert/测试） | `plan_items` + `test_item_split_is_disjoint` |
| 命令可跑 | 待调度方实跑 | 本会话未执行；`data`/`annotate`/`seller`/`train`/`eval`/`ocr`/`compare`/`prefill`/`curve`/`cost`/`cards`/`all --smoke` |
| 测试 | 待调度方实跑 | `tests/` 5 个文件 |
| 工程门 | 待调度方实跑 | ruff/format/compileall/pytest/CI |
| CI | 已创建、未跑 | `.github/workflows/chl20.yml` |

## G3 事实

| 项 | 状态 | 说明 |
|---|---|---|
| kappa/Wilson | 纸面通过 | 与第 14 章同口径；本章 `metrics.py` 自写 |
| token 算术 | 纸面通过 | 1024×1000 + 50×1000，×1.05 ≈ 1,127,700/千张；不写单价 |
| 模型名/版本/价格 | 无 | VLM 不写产品名/版本/单价 |
| 数据计数 | 以 `summary.json` 为准 | 正文不预填未复跑的读数 |

## G4 教学

| 项 | 状态 | 说明 |
|---|---|---|
| 概念簇 ≤3 | 通过 | C20-1 标注集/一致性；C20-2 路线/拆分评测；C20-3 成本/交付 |
| L1→L2→L3 | 通过 | L1 §1–§4 + `data`/`annotate`/`seller`/`train`（单 seed）/`eval` + 必做 1–4；L2 §1–§7 + 3 seed 待补（当前仅 2004）+ `ocr`/`compare`/`prefill`/`curve`/`cost` + 必做 5–9；L3 选做 6–7/挑战 |
| L2 3-seed 附加验收 | **未完成** | 只跑了 seed 2004；2005/2006 未跑，`train.json` 标 `single_seed_only` |
| 禁用词 | 通过 | 未出现“显然/易得/众所周知” |
| 练习可做 | 纸面通过 | 必做 9、选做 7、挑战 3；命令与产物对应 |
| 每节目标/一句话 | 通过 | 每节有“本节目标”与“带走的一句话” |

## G5 一致

| 项 | 状态 | 说明 |
|---|---|---|
| `category` | 通过 | 沿用第 19 章；平台品类只做映射表；无 `object_type` |
| 构造标注模拟 | 通过 | 正文/数据卡/README 三处标；`--labelers` 可替换 |
| 虚构串 | 通过 | `M42`/`T08`/`305`；`305` 只作序列串 |
| 价格/品牌/型号 | 无 | 不写真实价格/品牌/真实型号 |
| §6.24 登记 | 已登记 | `docs/case-shiguang.md` §6.24；正文引用已改为正式条目 |
| 总体 | **通过（seller CI/一致性遗留）** | `data/images` 已重跑（blur 0/1/2）；results 的 train/eval/curve/ocr/routes/compare/cost 已回填；seller joint 0.5 由 compare 回填，CI/item consistency 待单跑 |

## G6 工程

| 项 | 状态 | 说明 |
|---|---|---|
| 类型注解/logging | 纸面通过 | 主要函数有类型注解；本目录不涉及服务日志 |
| README/卡片 | 已写 | README/DATA_CARD/MODEL_CARD/RUNS/EVAL/FAILURES |
| 依赖锁版本 | 已写 | requirements.txt |
| 无密钥 | 通过 | 无 API key/密钥 |
| OCR 自包含 | 通过 | 不 import 第 19 章代码；自带测试 |
| CLIP 预处理 | 纸面通过 | 选做 6 写“按第 19 章 config 配置，不假定 96×96” |
| CI | 已创建；待调度方实跑 | 见 G2 |

## G7 时效/算力

| 项 | 状态 | 说明 |
|---|---|---|
| 工具层标注 | 通过 | VLM/OCR 产品只给地图/链接；不写版本/价格/排名 |
| 算力口径 | 通过 | 方案基线=免费 GPU；本章 CPU 降级；GPU 可选、不填读数 |
| VLM 未实测 | 通过 | 准确率“未实测”；token/费用“估算”；点不进实测曲线 |
| 真实 OCR | 未调用 | 只做 5×7 规则读字；标“不是 OCR 产品” |

## G8 AI 审查

| 项 | 状态 | 说明 |
|---|---|---|
| review record | 已写 | `review-record/chl20.md` + 本目录摘要 |
| 未伪造读数 | 通过（遗留项已列） | results 读数已回填；seller joint 0.5 取 compare，CI/一致性待单跑；正文表 20.5 已按 routes/cost 回填 |
| 未验证项 | 已列 | 见 G2/G6 与 review record |
| 终读易混点 | 纸面通过 | gold vs truth、一致率 vs kappa、字段预填 vs 自动、300 张 vs 第 19 章 480 张 |

## 结论

- **评审通过**；发布前复核见 `review-record/chl20.md` §8：工程门、3-seed、seller CI、发布配置与渲染验证。
- 不把“起草完成”写成“已通过”；不把“设计值”写成“实测读数”。
