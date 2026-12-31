# B13 检查清单

## 内容与边界

- [ ] H1 为 `# 监控与 MLOps`，不写章号；wrapper 为 `book/common/monitoring-mlops/wrapper-b.qmd`，生成章 `book/track-b/13-monitoring-mlops.qmd` 共享段与 `body.qmd` 一致、不手改
- [ ] 共享标记恰好一对，`BEGIN` 与 `END` 之间只空行
- [ ] 3 个概念簇（可观测性；告警、SLO 与回滚/事故响应；漂移、质量监控与 MLOps 复现闭环）；§1 真实一天与 L3 地图不计簇，不加第 4 簇
- [ ] §1 用 1–2 句写 B 侧映射（特征读取 → 模型打分 → 返回；没有 Agent 工具循环与逐 token 生成；Token 与工具调用只在调用 LLM 或外部工具时适用）；章首 callout 的“B 侧读法”一行保留并指向 §1
- [ ] §1 只按名称回链 B1/B2/B8/B10/B11/B12；不出现“拾光集市”与平台事实；不新增案例圣经条目；不引读数
- [ ] 回链 B8（PSI/特征稳定性）与 B10（指标层漂移）；不重推 PSI 公式推导、业务分箱、指标树/看板设计
- [ ] 公共正文“数据管道章”在本册指 B1，wrapper/README 已说明
- [ ] 基础册引用均带“基础册”前缀；不写方向名、内部案例编号、裸章号、手写图表号
- [ ] 夹具标“测试夹具，不是数据集；不用于业务读数/不作为案例数据引用”；SLO/阈值/窗口/分桶为示例参数
- [ ] 实际夹具口径写全：`drift` 小样本顶层 `ok_with_skip`、退 1；`trace` 缺陷日志的 `failed` 为 `required_fields`/`allowed_values`/`timestamps`/`durations`（`end_ts` 早于 `start_ts`，Span 名 `reversed_time`）/`parent_links`/`parent_child_time_order`；错误预算用 `alerts` 的 `slo_observations`；`alerts` 默认夹具重复规则同时静默，通知为 `suppressed_by_silence`（未静默的重复规则才是 `suppressed_by_dedup`）
- [ ] L1/L2 离线 CPU-only 夹具回放；L3 真实平台只给地图并标“未验证”

## 代码与工程

- [ ] 公共模块 `code/shiguang/common/monitoring-mlops/` 为六子命令唯一实现；`b13` 只编排调用，不重造检查逻辑
- [ ] `mlops_review.py --mode run/defects/model-review` 默认读公共夹具；相对路径按调用者 cwd 解析；退出码 0 仅 `ok`、1 `fail`/`ok_with_skip`/`skip`、2 参数或输入错误
- [ ] 副本只写 `out/`，不改公共夹具源；`--keep-model-review` 只在 `--mode model-review` 下生效；不建 `b13/fixtures/`
- [ ] `practice.py` 4 个 TODO 默认 skip；`tests/test_b13.py` 覆盖编排/缺陷副本/model-review/错误/相对路径/汇总规则/练习断言
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（写作会话未执行；待调度方实跑，见 `RUNS.md`）
- [ ] 不把密钥写进代码；不联网、无 API key、无 GPU、无 Docker

## 文档与复跑

- [ ] `README.md` 从零可复跑，命令按 cwd 写清，含公共夹具相对路径与预期输出字段
- [ ] `RUNS.md` 如实标未跑/未验证；`review-record.md` 按意图、改动、我跑了什么、我查了什么、发现、结论、残余风险写
- [ ] 未建 `book/track-b/assets/images/b13/`；复用共享正文 3 张图与 10 张表
- [ ] 未改主 `book/_quarto.yml`、`book/track-b/_quarto-publish.yml`、`published.txt`、`index.qmd`、`modules.json`、其他章；`book/track-b/_quarto.yml` 只加一行预览条目
