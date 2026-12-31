# C15 自查清单（CHECKLIST）

> 测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经。

## 范围与概念

- [x] 方向 C 第 15 章 C15；独立章，不走公共源；H1 `# 简历与项目讲述`，不写章号。
- [x] 3 个概念簇：C-C15-1 简历项目条目与量化写法（§2–§3）；C-C15-2 STAR 项目讲述（§4）；C-C15-3 常见追问与证据对齐（§5）；§1、§7、§8 L3 不计簇；§6 工具验证；统一验收只看 L1/L2。
- [x] 术语（简历项目条目、量化写法、角色边界、证据指针、算力前提、复现等级、STAR、常见追问、证据对齐、未验证说明、红线等）首次出现给定义与类比，不拆簇。
- [x] 不重讲 C14 证据链/四入口/六段故事/1 与 3 分钟版本/追问应答；不重讲 C1–C13 方法实现与基础册第 36/58/47/50/62/63 章同层；不展开 C16、E5；不复制 A20/B16 的正文、代码、夹具；不写方向名、裸章号、内部案例编号、手写图表号、内部主机名/账号/资源表名。

## 数据与边界

- [x] C15 不新增数据事实、不生成派生清单；全部使用静态构造测试夹具；正文需要数据时直接给出静态构造夹具并标注“构造示例”；不读取、不生成、不修改任何已登记内部清单或派生包；不写内部案例编号、`§6.35`/`§6.15–§6.19`、`manifest.json` 或派生计数。
- [x] 项目类别按名称点名 P2 小 GPT、P3 图片理解、P5-C 继续预训练与推理 benchmark、P6 毕业项目，只作项目类别，不附读数、不写已上线、不写就业承诺。
- [x] 合规台账只写流程与检查项，涉及规则判断标注“不构成法律意见”，不写未登记的法律结论。
- [x] `fixtures/`/`README.md`/`RUNS.md`/`CHECKLIST.md` 开头统一夹具声明；每个夹具带 `_notice`。
- [x] 所有数据子命令输出 `stage`、`status`、`passed`、`failed`、`skipped`、`assumptions`、`unverified`、`fixture_note`、`not_real_hiring: true`；`status` 三值（`ok`/`ok_with_skip`/`fail`）、退出码 0/1/2；`skip` 与 `ok_with_skip` 不算通过。
- [x] 阶段子命令与 `summary` 的夹具参数显式传入、无默认（`figures --out` 可选）；`summary` 必须给三个夹具路径；缺参/非法退 2 并打 `error:`。
- [x] 不写“真实上线/真实项目/就业承诺/薪资/面经/榜单”；不设价格/榜单字段；不构成法律意见。

## 代码与工程

- [x] 仅 Python 3.12 标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU/API key/Docker/云账号；不访问服务器、不占 GPU、不使用任何 GPU 资源、不改 GPU 资源表也不回填；不导入 PyTorch/NumPy/matplotlib 等。
- [x] 子命令与入口：`bullets`/`star`/`followups`/`summary`/`check`/`figures`；退出码 `ok`→0，`ok_with_skip`/`fail`→1，参数/输入/夹具/规则文件错误→2（stderr `error:`）。
- [x] 三阶段夹具前缀 `CR`/`CS`/`CF`；正常/缺陷夹具各一对；`contract.json` 规则文件定义必填字段、四件套、九类追问、允许状态、过度声称词表与示例参数。
- [x] 运行命令与工程门：已备齐命令链、夹具与测试；正文 §6 已写 `python -m pip install -r requirements.txt` 安装依赖；本环境未执行 `python main.py ...`、`pytest`、`ruff`、`compileall`、`figures`、`quarto render`，待调度方实跑（见 `RUNS.md` 与 `review-record.md`）；不写成“已通过”。
- [x] 正文只贴 ≤30 行关键片段并给文件路径与预期输出；长代码回仓库路径。

## 图表

- [x] 2 对浅/深 SVG：`book/track-c/assets/images/c15/fig-c15-1-evidence-to-bullet-{light,dark}.svg`、`fig-c15-2-star-followup-decision-{light,dark}.svg`；正文写 `assets/images/c15/...`，`{.only-light}`/`{.only-dark}` 各引一次；`make_figures.py` 可按同模板重生成 2 对 SVG；不做动画；双主题目检未运行（待调度方）。
- [x] Mermaid 2 张（§5 追问回答三步、§6 c15 命令链与 C16 交接）；不引用项目外 `book/assets/`；图表自动编号；正文不写手写图表号。
- [x] §8 L3 表含“验证状态”列（逐行“未验证”），表前有回链句说明 C14 §8 末行展开为五类；不写“待实跑”“若资源允许可跑”。

## 结构门与文件

- [x] 正文 `book/track-c/15-resume-project-story.qmd`；代码 `code/shiguang/track-c/c15/`；图片 `book/track-c/assets/images/c15/`。
- [x] 不改主 `book/_quarto.yml`、不改其他章、不改案例与定稿文档、不改 GPU 资源表、不发布、不写 `published.txt`。
- [x] `book/track-c/_quarto.yml` 的 `chapters` 已追加本章、`book/track-c/index.qmd` 已加入口（按既有先例做本地预览）；`GLOSSARY.md` 已补同名词条 C15 口径注记、“算力前提”条目（引附录五第 4 节）与 C15 说明块；未改 A20/B16 原义。
