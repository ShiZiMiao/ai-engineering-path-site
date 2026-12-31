# A17 review record

> 写作环境未获命令执行授权（沙箱禁止执行属常态），`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**，**待调度方实跑**，见 `RUNS.md`。

## 本次运行记录

- 待调度方在 `code/shiguang/track-a/a17/` 实跑后回填命令、结果、退出码、未验证项与日期；本节当前留空占位。

## 意图

为方向 A 第 17 章（A17）《产品化：发布助手》新增独立章 `book/track-a/17-product-release-assistant.qmd`、2 组浅/深 SVG 与离线教学代码 `code/shiguang/track-a/a17/`；不走公共源，不改 `book/common/`、公共代码、A1–A16 与 `docs/case-shiguang.md`。

## 改动

- 新增 `book/track-a/17-product-release-assistant.qmd`：YAML `crossref`、H1 `# 产品化：发布助手`、轻量章首 + 折叠 callout、§1“这份工作的真实一天”（承接 A16 章末问题）、§2–§8 正文、§9 L3 地图、章末练习与验收（必做 8 / 选做 3 / 挑战 2 / 验收 L1/L2 / 自检 8 题 / 用时 / 下一章问题 A18 / 主流做法）。
- 新增 `book/track-a/assets/images/a17/`：`fig-a17-1-product-loop-{light,dark}.svg`、`fig-a17-2-release-gate-{light,dark}.svg`（2 组浅/深，无动画）。
- 新增 `code/shiguang/track-a/a17/`：`data.py`、`object_store.py`、`assistant.py`、`permissions.py`、`release_gate.py`、`main.py`、`practice.py`、`fixtures/`、`tests/test_a17.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`DATA_CARD.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`、`.env.example`。
- 预览挂载：按 A13–A16 先例更新 `book/track-a/_quarto.yml`、`book/track-a/index.qmd`、`.github/workflows/track-a.yml`（仅预览/CI），新术语加入 `GLOSSARY.md` 标 A17 归属；未动主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`，不发布。
- 案例圣经 §6.33 来源路径改动由主编登记，本目录不直接改 `docs/case-shiguang.md`。
- 审核意见小修：`main.py` 新增 `cases` 子命令、`--rollback` 追加回滚审计并写 `event`；`object_store.py` 补 WebP 元数据清理与 policy 缺省说明；`permissions.py` 的 `can_perform` 省略 `owner` 拒收、`approval_decision` 校验 `actor["role"]`、`canonical_record` 对整条记录（含额外字段）取哈希；`release_gate.py` 把 `previous_version` 纳入必填版本指针；`assistant.py` 的 `edit` 生成新版本并保留 `draft_versions` 历史；`practice.py` docstring 与各模块口径对齐；正文、README、CHECKLIST、RUNS、DATA_CARD、GLOSSARY 同步修订。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**；仅静态核对与人工走查：
  - 截图不适用；SVG 用与 A10 相同的浅/深配色变量与 `viewBox` 结构；`fig-cap`/`fig-alt` 齐全；浅/深图均单独成块。
  - 逐段核对正文引用的 `@fig-`/`@tbl-` 标签与定义一一对应。
  - 静态走查 `data.py`→`object_store.py`→`assistant.py`→`permissions.py`→`release_gate.py`→`main.py` 的导入、函数名与字段名一致；`fixtures/` 与 `README.md` 命令、预期输出一致；`practice.py` 4 个 TODO 与 `tests/test_practice.py` 断言口径一致。
  - 静态核对：正文不写内部案例编号、方向名、裸章号、手写图表号；不出现“合规通过/允许上线”；不调用真实对象存储/OCR/VLM/LLM；不 import A12–A16 目录。

## 我查了什么

- 核对案例集口径：`data.py` 的字段、种子（`3021`/`3022`）、60+60 规模、36/12/12 切分与案例圣经 §6.33 一致；`risk_flags` 只用裁决给出的四个枚举；`price_suggestion` 为整数元区间构造值，不实现公式、不声称来自模型、不用于评测；`DATA_CARD.md` 写“教学夹具枚举/构造值，不是平台规则”。
- 核对发布门口径：只读 `regression_gate_status`、`compliance_recommendation`、`eval_set_version`、`compliance_record_version` 与助手/提示/规则/数据版本；回归门只认 `pass`、合规建议只认 `all_ok_requires_human_gate` 且需人工审批，其余阻断；不新增上游枚举名。
- 核对上传覆盖：对象存储适配器、HMAC 预签名（过期+作用域+签名）、直传/代理边界、类型/大小/魔数/文件名/校验和、PNG `tEXt` 与 JPEG APP1/APP2/COM 清理、配额、保留期、扫描状态门控均进正文与离线用例；分片/断点续传/真实病毒扫描/压缩/CDN 只在边界段、§9 L3 与挑战 1。
- 核对 A17/A18 边界：A17 只做发布助手版本自身的发布门 → 分桶灰度 → 即时反馈 + 护栏 + 回滚；不实现 A/B 实验、曝光埋点或增长看板；正文对 A18 只点名。
- 核对篇幅：以 `count_cjk.py` 实跑为准（未运行，待回填）；按章节预算静态估算落点约 8,000，超限时只压 §1 与章末解释。

## 发现与已知限制

- 沙箱未执行命令，`pytest`/`ruff`/`compileall`/`quarto render` 与字数统计待调度方实跑回填。
- 真实对象存储/第三方 API/真实部署/监控平台、分片与压缩未实现；L3 地图只给类别、前提、风险与验证点，未验证。
- 截图为人工检查项，未在浏览器中目检双主题渲染。

## 结论

改动口径已在正文、SVG、a17 代码、夹具、测试与文档中对齐；本环境未执行命令，工程门、字数与 render 待调度方实跑后回填。
