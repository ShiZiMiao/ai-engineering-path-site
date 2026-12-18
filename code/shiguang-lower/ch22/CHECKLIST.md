# 第 22 章工程检查清单

> 本环境未执行 Python；`ruff`/`format`/`compileall`/`pytest`/`quarto`/CI 均由调度方实跑，未跑项标“待调度方实跑”，不写成通过。
> 旧 `archive/`/`results/` 已在 `.gitignore`；交付前由调度方删除旧目录或跑 `python main.py all` 重建覆盖，旧报告不作为当前结果。

## G1 结构

- [x] 代码在 `code/shiguang-lower/ch22/`，没有写到 `code/shiguang/ch22/`。
- [x] 正文路径为 `book/foundation-lower/22-review.qmd`。
- [x] 图片路径为 `book/assets/images/chl22/`，深浅色成对。
- [x] 六个动作：`archive`、`inventory`、`quality`、`cost`、`claims`、`report`。

## G2 代码

- [ ] `python main.py archive`（待调度方实跑）
- [ ] `python main.py inventory`（待调度方实跑）
- [ ] `python main.py quality`（待调度方实跑）
- [ ] `python main.py cost`（待调度方实跑）
- [ ] `python main.py claims`（待调度方实跑）
- [ ] `python main.py report --project p2`（待调度方实跑）
- [ ] `python main.py all`（待调度方实跑）
- [ ] `pytest`（待调度方实跑）
- [ ] `ruff check .`（待调度方实跑）
- [ ] `ruff format --check .`（待调度方实跑）
- [ ] `python -m compileall -q .`（待调度方实跑）

## G3 事实

- [x] 三份档案为构造审计副本；正文/README/代码注释均标注。
- [x] 不引用第 11/20/21 章读数作为本章构造读数。
- [x] 成本不折金额；`rates.example.json` 全为 `null`。
- [x] 不写价格、榜单、真实模型名/版本。
- [x] 链接只给官方文档入口；写作时核对。

## G4 教学

- [x] 3 个核心概念簇：证据链、数据质量审计、结论强度。
- [x] L1/L2/L3 分层；L3 可跳过。
- [x] 三遍法：直觉→代码→原理/边界。
- [x] 练习分必做/选做/挑战；L1 四命令，L2 报告+8 条分级+改写 2 条。
- [x] 无“显然/易得/众所周知”。

## G5 一致

- [x] 四级统一为“实测/受控对比/估算/推测”；GLOSSARY 已补本章复用术语（实验复盘/实验档案/证据链/数据质量审计/成本账/单位口径/可信结论清单/未验证），四级合并在“结论强度”条目。
- [x] 测试集/评测集/验证集不混用。
- [x] 第 20 章的“本机实测/估算/未实测”继续标读数来源；本章四级只标结论。
- [x] 三卡字段与第 11/20 章口径一致；不新增指标卡/成本卡。

## G6 工程

- [x] 运行时零第三方依赖。
- [x] 无密钥、无 API；`.env` 不适用（豁免理由见 README）。
- [x] 无 lock 文件（豁免理由见 README）。
- [x] `pytest`/`ruff` 版本固定在 `requirements.txt` 与 `pyproject.toml`。
- [x] `README.md` 给出安装、命令、预期输出与边界。
- [x] `review-record.md` 记录 AI 代码审查。
- [x] CI `chl22.yml` 已按 `chl20.yml`/`chl21.yml` 惯例添加（待调度方实跑）。

## G7 时效/算力

- [x] 原理层：证据链、数据质量审计、成本口径、结论强度。
- [x] 工具层：MLflow/W&B、Great Expectations/pandera、Quarto 只给地图/链接。
- [x] CPU-only；无 GPU/API；全流程秒级。
- [x] 成本不折金额；缺费率显示“未配置费率”。

## G8 AI 审查

- [x] `review-record.md` 记录意图、改动、未跑项、残余风险。
- [ ] 调度方实跑后补“我跑了什么”的命令与输出（待调度方实跑）。
- [x] 未跑项不写成通过；不使用“AI 自动生成”作为不验证的理由。
