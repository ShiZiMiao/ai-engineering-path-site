# C16 自查清单（CHECKLIST）

> 测试夹具/构造示例，不是数据集、不是题库、不是公司面经；不用于业务读数；不进入案例圣经。

## 范围与概念

- [x] 方向 C 第 16 章 C16；独立章，不走公共源；H1 `# 面试：本方向八股与业务场景`，不写章号；C 册末章，章末块内写“C 册收束”，不设“下一章问题”，不新增册末页。
- [x] 3 个概念簇：C-C16-1 本方向核心概念追问（§2）；C-C16-2 业务场景题（§3）；C-C16-3 领域表达、项目混合追问与模拟问答（§4–§5）；§1、§7、§8 L3 不计簇；§6 工具验证；统一验收只看 L1/L2。
- [x] 术语（本方向核心概念追问、回答五段、七类问题域、业务场景题、七步、六类场景、领域表达与证据对齐、四类领域题、项目混合追问、模拟问答、红线）首次出现给定义与类比；同名术语只回链不重复定义；`GLOSSARY.md` 已在 B17/A21 六个同名词条上补 C16 口径注记（C 侧七类问题域、四类领域题、算力前提、C 册收束），不改原义、不并列重复新增；新增 C 侧特有词“四类领域题（C 侧）”。
- [x] 不重讲 C15 条目/量化/STAR/九类追问、C14 证据链/四入口/六段故事与 C0–C13 方法实现；不展开 E5 题单与系统设计模板；不复制 A21/B17 的正文、代码、夹具；不写方向名、裸章号、内部案例编号、手写图表号、内部主机名/账号/资源表名。

## 数据与边界

- [x] 不新增数据事实、不改 §6.15–§6.19 读数；数据事实只按名称引用 P5-C 继续预训练与对齐实验包；正文不写 `§6.35`、派生计数或任何 `§6.x`；不读取、不生成、不修改任何内部清单或派生包；全部使用静态构造夹具并标“构造示例”。
- [x] 项目类别按名称点名 P2 小 GPT、P3 图片理解、P5-C 继续预训练与推理 benchmark、P6 毕业项目，只作项目类别，不附读数、不写已上线、不写就业承诺。
- [x] 合规台账只写流程与检查项，涉及规则判断标注“不构成法律意见”，不写未登记的法律结论；不说“肯定合规”。
- [x] `fixtures/`、`README.md`、`RUNS.md`、`CHECKLIST.md` 开头统一夹具声明；每个夹具带 `_notice`。
- [x] 所有数据子命令输出 `stage`、`status`、`passed`、`failed`、`skipped`、`assumptions`、`unverified`、`fixture_note`、`not_real_interview: true`；`status` 三值、退出码 0/1/2；`skip` 与 `ok_with_skip` 不算通过。
- [x] 阶段子命令与 `summary` 的夹具参数显式传入、无默认（`figures --out` 可选）；`summary` 必须给三个夹具路径；缺参/非法退 2 并打 `error:`。
- [x] 不写“真实上线/真实项目/就业承诺/薪资/面经/榜单/押题/内推”；不设价格/榜单字段。

## 代码与工程

- [x] 仅 Python 3.12 标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU/API key/Docker/云账号；不访问服务器、不占 GPU、不使用任何 GPU 资源、不改 GPU 资源表也不回填；不导入 PyTorch/NumPy/matplotlib 等。
- [x] 子命令与入口：`concepts`/`scenarios`/`expression`/`summary`/`check`/`figures`；退出码 `ok`→0，`ok_with_skip`/`fail`→1，参数/输入/夹具/规则文件错误→2（stderr `error:`）。
- [x] 三阶段夹具前缀 `TQ`/`SC`/`AN`；正常/缺陷夹具各一对；`contract.json` 规则文件定义必填字段、七类问题域、六类场景、步骤枚举、过度声称词表、红线词表与示例参数。
- [ ] 运行命令与工程门：已备齐命令链、夹具与测试；正文 §6 已写 `python -m pip install -r requirements.txt` 安装依赖；核心命令读数由调度方实跑回填（`concepts` 7、`scenarios` 6、`expression` 5、`summary` 18、`check` 5 组断言通过）；缺陷夹具命令、`pytest`、`ruff`、`compileall`、`figures`、`quarto render` 待调度方实跑（见 `RUNS.md` 与 `review-record.md`）；不写成“已通过”。
- [x] 正文 §2 问题域表前有前导空行（pipe table 与上一段分开），`@tbl-c16-1-question-topics` 可注册；显存示例与问题域表的 ZeRO/数据并行表述对齐 C7（先看模型状态是否放得下；ZeRO 是数据并行组内分片，不是与数据并行并列的替代方案）；表前有回链读法提示，表后说明术语见回链章；§4 表前说明“回答落点地图，不是术语表”；§3 七步补每步输出与先问理由（含“监控告警”输出）；§5 自评标准；§6 补 venv、三条缺陷夹具命令指向 README §4、片段顺序差异、`align_answers` 默认不校验、退出码口径（0 成功 / 1 未通过（`fail` 或 `ok_with_skip`）/ 2 输入错误）；§7 处置改“至少 4 步”；§8 ATS 回链句改“不在本章重复”；必做 2/3 补回链章与回查提示；用时补“首次装依赖与回查 C 章另计”；`concepts_ok.json` 去重复“回链 C7”。
- [x] 收尾轮（2026-12-29）：第 2、3 轮主编与读者复核均「通过」；新建 `review-record/c16.md`（G1–G8、字数、未验证、发布差距）；`GLOSSARY.md` 六条 C16 注记 + “四类领域题（C 侧）” + C16 说明块、`book/track-c/_quarto.yml:26`/`index.qmd:23` 登记均已就绪；`_count.py` 仍留目录（README 已注明可删）。
- [x] 正文只贴 ≤30 行关键片段并给文件路径与预期输出；长代码回仓库路径。

## 图表

- [x] 2 对浅/深 SVG：`book/track-c/assets/images/c16/fig-c16-1-question-to-answer-{light,dark}.svg`、`fig-c16-2-scenario-steps-{light,dark}.svg`；正文写 `assets/images/c16/...`，`{.only-light}`/`{.only-dark}` 各引一次；`make_figures.py` 可按同模板重生成 2 对 SVG；不做动画；双主题目检未运行（待调度方）。
- [x] Mermaid 2 张（§5 混合追问与模拟问答、§6 c16 命令链）；不引用项目外 `book/assets/`；图表自动编号；正文不写手写图表号。
- [x] §8 L3 表含“验证状态”列（逐行“未验证”），表前有回链句说明 ATS/简历筛选回链上一章 L3 地图。

## 结构门与文件

- [x] 正文 `book/track-c/16-interview-c-track.qmd`；代码 `code/shiguang/track-c/c16/`；图片 `book/track-c/assets/images/c16/`。
- [x] 不改主 `book/_quarto.yml`、不改其他章、不改案例与定稿文档、不改 GPU 资源表、不发布、不写 `published.txt`。
- [x] `book/track-c/_quarto.yml` 的 `chapters` 已追加本章、`book/track-c/index.qmd` 已加入口（按既有先例做本地预览）；`GLOSSARY.md` 已补 C16 注记与 C 侧特有词；未改 A21/B17 原义。
- [x] 章末块：必做 1–7、选做 1–5、挑战 1–3、验收只看 L1/L2、自检先问后答 8 题、用时；用时后写“C 册收束”（含定稿就业验收要点、附录七能投/不能投/还差什么原句、算力前提、不做就业承诺）；随后“本章写作时的主流做法是”；不设下一章问题。
