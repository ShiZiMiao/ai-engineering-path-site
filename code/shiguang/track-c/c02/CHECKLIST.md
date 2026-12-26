# C2 检查清单

## 内容与边界

- [ ] §1 为训练/对齐实验后的评测工作日场景；只读引用基础册第 50 章合成评测集并标“构造输出，不是真实模型推理；见基础册第 50 章，复跑为准”
- [ ] 不新增数据事实/ID/字段/seed/切分/读数；不写内部案例编号 `§6.x`；不提前使用 §6.35 P5-C
- [ ] 不重讲基础册第 50 章同层协议与 Wilson 推导；judge 偏差与缓解只回链第 50 章 §50.4；校准/可靠性图/Brier 回链第 29 章 L3，ECE 定义见本章 §8（第 29 章未讲），均不纳入验收
- [ ] 不展开 C10 对齐实验、C12 推理性能、C8 大规模数据工程与 B9 的 A/B 实验设计
- [ ] 术语统一：模型能力回归评测/退化评测；全章用“评测集”不混用“评估集”；区分测试集/评测集、软件测试/模型评测
- [ ] L1/L2 离线 CPU-only、规则桩 judge；L3 真实 API/模型只标“未验证”，不进验收
- [ ] 复现清单按内容规范列 7 项（代码 commit、数据版本与数据卡、模型卡、超参与 seed、运行环境、复跑命令、结果记录位置），§1（wrapper 与生成章）、自检、`repro_check.py`（8 个顶层字段含 `environment`、`hyperparams`、`seed`）、`practice.py`、`GLOSSARY.md` 五处一致
- [ ] 训练 smoke test 只写“启动、loss 有限、日志完整、同 seed 复现”，不写未实现的保存/加载

## 代码与工程

- [ ] `common/evaluation/` 为唯一指标/一致性/区间/门禁实现；c02 只读调用 `gate` 与 `judge_stub`，不重复实现指标
- [ ] 公共包没有 `pass_all/overall` 固定汇总与污染检查命令，正文/README/练习不指向不存在的接口
- [ ] 本目录提供 `judge_bias.py`（位置/长度偏差对照）与 `contamination_check.py`（pass/fail/skip）最小演示
- [ ] 退化候选命令路径为 `../../common/evaluation/fixtures/fixture_candidate_degraded.json`
- [ ] `fixtures/` 标“构造示例/测试夹具，不是数据集”；不使用已登记 ID 前缀
- [ ] `smoke_and_regression.py`、`repro_check.py`、`judge_bias.py`、`contamination_check.py` 退出码 0/1/2 与 README 一致
- [ ] `pytest` 通过；practice 4 个 TODO 默认 skip
- [ ] `ruff check .`、`ruff format --check .`、`python -m compileall -q .` 通过（待调度方实跑）
- [ ] 不把密钥写进代码；不联网、无 API key、无 GPU

## 文档与复跑

- [ ] README 从零可复跑；`RUNS.md` 实际输出已回填（待调度方实跑）
- [ ] `review-record.md` 按内容规范 §2.10 写意图、改动、我跑了什么、我查了什么、发现、结论、残余风险
- [ ] 未跑项如实标“未验证”，不写成已通过
