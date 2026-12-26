# B2 自检清单

> 构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经。
> 本轮为首次起草；沙箱未实跑，勾选项待调度方复跑后按实际更新。

- [x] `book/common/evaluation/wrapper-b.qmd` 已创建：YAML `crossref`、H1 `# 评测体系`、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、统一收束句、唯一一对共享标记（中间只有空行）、章末练习/验收/自检/用时/下一章问题
- [x] wrapper 只写章首、§1 与章末块；不写共享定义、公式、表、图与共享代码说明；不手改 `body.qmd`、`wrapper-c.qmd`、`modules.json` 或生成章共享段
- [x] 收束句为统一口径“下面 §2 起是评测的公共核心，指标、评估数据与层级口径以公共源为准。”
- [x] §1 保持通用离线评估工作日场景；未写内部案例编号（`§6.x`/`§3.x`/`case-shiguang`）、未写具体读数/字段/ID/seed；只读点名“基础册第 29 章登记的合成键盘评估样本”
- [x] B2 必做、选做、挑战、验收与自检中无 LLM-as-judge、真实 judge 或 kappa 必做项；选做 4 只作只读阅读、不计入验收
- [x] 排序指标 L1 只要求 Recall@K、MRR、NDCG 的基本含义与选型；截断/位置敏感性最小示例在选做；未要求 MAP 计算
- [x] 未创建 `book/track-b/assets/images/b02/` 下的任何图片文件，正文未引用外部图片；未新增 SVG/动画
- [x] `code/shiguang/track-b/b02/` 只交付薄壳：`report_check.py`、构造夹具、`practice.py`、测试、`EVAL_PROTOCOL.md`、README/RUNS/CHECKLIST/review record；未重复实现指标、区间、校准、回归门禁；切分/泄漏演练走公共数据管道包 `check`
- [x] 夹具与 README 统一标“构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经”；不使用已登记 ID 前缀（`EV`/`SP`/`KB`/`RQ`/`PV`/`PR`）
- [x] 统一用“模型能力回归评测”/“退化评测”，未写“模型回归评测”；未混用测试集/评测集
- [x] 公共源已落地：`book/common/evaluation/`、`code/shiguang/common/evaluation/`、`code/shiguang/common/data-pipeline/` 均有调度方实跑记录；b02 文档已改为不写“公共源未冻结/尚未落地”
- [x] 必做 3 的切分/泄漏演练已改为可执行入口：`code/shiguang/common/data-pipeline/` 的 `clean-dedup-split` 与 `check`（含 `fixture_timestamp_leak.csv`，预期退出码 1）
- [x] `report_check.py` 禁用术语现按失败处理：`status="fail"`、输出 `banned_terms`、退出码 1；测试改为断言失败
- [x] 构造夹具 `command` 字段改为可执行命令（`python report_check.py --report ...`），不再引用不存在的 `main.py eval`
- [x] 排序指标在公共核心补英文全称与基本含义，并回链基础册第 53 章；泄漏/样本偏差数量在目标、正文与验收统一为五类/四类
- [x] 第 2 轮：公共核心校准回链改为“可靠性图/Brier 见基础册第 29 章 L3；ECE 定义见本节；Platt/Isotonic 基础册只点名，用法查 scikit-learn 校准文档”；删除“不纳入本章验收”与“C 册”；L2 目标/必做 4/选做 3/验收统一为按共享包做校准与区间对照
- [x] 第 3–4 轮：公共核心校准口径更新为“可靠性图/Brier 见基础册第 29 章 L3；ECE 定义见本节、基础册第 29 章未讲 ECE；Platt/Isotonic 基础册只点名，用法查 scikit-learn 校准文档；需要对照时按共享包 `calibration` 做对照，不重推公式；是否纳入本册 L2 以各册 wrapper 与验收为准”；wrapper-c 读法同步为“第 29 章（可靠性图/Brier 在 L3）建议补读”；B2 wrapper L2 校准要求保留
- [x] 第 2 轮：judge 四类偏差统一为“位置、长度、格式、自偏好”；训练 smoke test 补“能保存与加载”；§5 目标改为“五个例子”；§8 改为“数据夹具以 fixture_ 开头（contract.json 为契约配置）”并同步公共 evaluation README
- [x] 第 2 轮：MRR 明确不按 K 截断；`metrics.py` 文档、`README.md` 与新增测试 `test_mrr_is_not_truncated_by_k` 对齐
- [x] 第 2 轮：wrapper-b 读法补基础册第 25 章回链；章末命令口径补 `data-pipeline/README.md`；必做 3 给出带 `--out-dir`/`--contract` 的完整命令
- [x] 第 2 轮：`EVAL_PROTOCOL.md` 拆为字段核对命令与评测/门禁复跑命令；`review-record.md` 范围与改动摘要已与正文同步（含 body/生成章）
- [ ] `python report_check.py` 两份夹具（预期 pass/fail）、`pytest`、`ruff check`、`ruff format --check`、`compileall`（b02 与 common/evaluation）：待调度方实跑
- [ ] `python scripts/build_track_common.py --check` / `check_track_common.py`：公共源与生成章本轮已同步，待调度方复跑确认 0 diff
- [ ] `scripts/count_cjk.py` 统计全章字数：待调度方复跑
- [ ] `quarto render book/track-b`：未做（待三册统一构建）
