# A17 检查清单

> 测试夹具，不是数据集；`data/` 为合成教学集，不是平台真实发布或图片数据。配额、保留期、阈值与灰度比例为示例参数，不是平台规则、SLO 或发布决定；不输出“合规通过/允许上线”。
> 写作环境未执行命令；以下“待实跑”项留待调度方/读者实跑后勾选，未勾选前一律视为未验证。

## 内容与边界

- [x] H1 为 `# 产品化：发布助手`，不写章号；正文 `book/track-a/17-product-release-assistant.qmd`；独立章、不走公共源、未改 `book/common/`
- [x] 3 个概念簇（发布助手产品链与对象存储；权限、审批与审计；发布门、灰度、回滚与反馈闭环）；§1 真实一天与 §9 L3 地图不计簇
- [x] §1“这份工作的真实一天”承接 A16 章末问题；构造教学场景，不写平台真实读数/商品/价格
- [x] 2 组浅/深 SVG 放 `book/track-a/assets/images/a17/`，正文写 `assets/images/a17/...` 并用 `{.only-light}`/`{.only-dark}`；不做动画
- [x] 基础册引用带“基础册”前缀；A 册用 A 前缀；正文不写内部案例编号（§6.x/P5-A/P1）、方向名、裸章号、手写图表号
- [x] 数据只用案例圣经 §6.33 登记的发布助手教学集（60 条草案 DA0001–DA0060、60 张合成图 PA0001–PA0060，`gen_seed=3021`、`split_seed=3022`、36/12/12、`license=教学示例`、`source=synthetic`），由 `a17/data.py` 生成；不新增数据事实
- [x] `risk_flags` 只用固定教学枚举 `low_quality_image`/`attr_mismatch`/`price_outlier`/`suspicious_title`；`price_suggestion` 为整数元区间教学构造值，不实现定价公式、不声称来自 P1 模型、不用于评测；两者在 `DATA_CARD.md` 声明“教学夹具枚举/构造值，不是平台规则”，不写入案例圣经
- [x] 夹具标“测试夹具，不是数据集”；阈值/配额/保留期/灰度比例为示例参数
- [x] L1/L2 离线 CPU-only；L3 真实对象存储/第三方 API/真实部署只给地图并标“未验证、可跳过、不纳入统一验收”；不出现“合规通过/允许上线”

## 代码与工程

- [x] 上传覆盖 L1/L2 离线项：对象存储适配器、HMAC 预签名（过期+作用域+签名）、直传/代理边界、类型/大小/魔数/文件名/校验和、PNG 文本块与 JPEG APP1/APP2 与 WebP EXIF/XMP/ICCP 元数据清理、配额、保留期、扫描状态门控；分片/断点续传、真实病毒扫描引擎、图片压缩、CDN 只给边界与 §9 L3，分片留挑战题
- [x] `assistant.py`/`release_gate.py` 只做发布助手版本自身的发布门 → 确定性分桶灰度 → 即时反馈 + 护栏 + 回滚；不实现 A/B 实验、曝光埋点或增长看板
- [x] 发布门只读清单夹具字段（`regression_gate_status`、`compliance_recommendation`、`eval_set_version`、`compliance_record_version`、模型/提示/规则/数据版本），不 import、不调用、不重跑 A12–A16 目录与脚本，不新增上游枚举名；回归门只认 `pass`，合规建议只认 `all_ok_requires_human_gate` 且仍需人工审批，其余一律阻断
- [x] 审计日志追加写 + SHA-256 哈希链，能检出篡改/删除/重排；四条角色与对象归属、职责分离、审批原因必填
- [x] `main.py` `data`/`cases`/`run`/`defects`/`release`/`check`；退出码 0 仅 `ok`、1 `fail`/阻断、2 参数或输入错误；副本写 `out/`、`data/` 运行时生成，均被 `.gitignore` 忽略
- [x] `practice.py` 4 个 TODO 默认 skip；`tests/test_a17.py` 覆盖生成、上传/预签名、助手流程、审批、审计链、发布门、灰度、护栏、回滚与 CLI
- [x] 不把真实密钥写进代码；`.env.example` 只有占位；不联网、无 API key、无 GPU、无 Docker
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（写作会话未执行；待调度方/读者实跑，见 `RUNS.md`）

## 文档与复跑

- [ ] `python scripts/count_cjk.py book/track-a/17-product-release-assistant.qmd` 正文 ≤ 8,300 CJK
- [ ] `quarto render book/track-a` 通过；`scripts/check_merged_numbering.py` 通过
- [x] `README.md` 从零可复跑，命令按 cwd 写清，含预期输出字段与先红后绿步骤
- [x] `RUNS.md` 如实标未跑/未验证；`review-record.md` 写意图、范围、检查项与残余风险
- [x] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`published.txt`、`docs/case-shiguang.md`、A1–A16、公共模块/公共代码
- [x] 起草交付阶段按 A13–A16 先例更新 `book/track-a/_quarto.yml` 的 `chapters`、`book/track-a/index.qmd` 目录、`.github/workflows/track-a.yml` 的 a17 依赖与循环（预览与 CI，不发布）；新术语进 `GLOSSARY.md` 标 A17 归属
- [x] 交付说明附“需登记：`docs/case-shiguang.md` §6.33 来源路径 `p5a/data.py` → `a17/data.py`”，写作者不直接改案例圣经
