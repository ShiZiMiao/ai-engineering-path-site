# 第 28 章数据与质量检查清单

> 当前阶段：主编已复跑 quality/pipeline/features/leak/check/pytest/ruff/format；compileall/render 未跑。已跑/未跑如实标记。

## 数据

- [x] 9 字段：`listing_id`、`listed_price`、`sold_price`、`condition`、`usage_months`、`switch_type`、`has_box`、`title`、`listed_at`
- [x] 240 行；`F0001`–`F0240`；seed=42；18 个月时间窗
- [x] 缺失：成色 14、使用月数 16、轴体 8、配件 10、日期 3（互不重叠）
- [x] 异常：`listed_price` 9999/9；`usage_months` −3/240
- [x] 重复：4 组完全重复 + 2 组同 ID 冲突
- [x] 别名/格式：成色 6、配件 7、轴体空格 5、日期 60
- [x] 已登记 `docs/case-shiguang.md` §6.9（240/234/51/229/137/47/45）
- [x] 主编复跑 `quality`：240 行、234 唯一 ID、51 行缺失、229 行清洗后、137/47/45 切分
- [x] 主编复跑 `pipeline`：21 列、135/46 行、train_mse=139.41、val_mse=756.17
- [x] `pytest`：27 passed / 9 skipped
- [x] `python main.py features` / `leak` / `check` 已复跑

## 代码

- [x] `data.py`：合成表与注入逻辑
- [x] `quality.py`：质量报告、清洗、按日期切分
- [x] `features.py`：插补、类别/时间/文本特征、缩放
- [x] `pipeline.py`：切分、`lstsq` 读数、泄漏诊断
- [x] `main.py`：`table`/`quality`/`features`/`pipeline`/`leak`/`check`
- [x] `practice.py`：6 个必做 TODO + 3 个 L3 TODO
- [x] `tests/`：pytest；`test_practice.py` 默认 skip
- [x] `DATA_CARD.md`、`README.md`、`review-record.md`
- [x] `requirements.txt`、`pyproject.toml`、`.gitignore`
- [x] 3 组图/6 个 SVG 已落 `book/assets/images/ch28/`
- [x] 正文 `book/foundation-upper/28-feature-engineering.qmd` 已起草

## 工程门

- [ ] `python -m compileall -q .`
- [x] `ruff check .`（主编复跑通过）
- [x] `ruff format --check .`（主编复跑通过）
- [x] `pytest`（27 passed / 9 skipped）
- [ ] `python main.py table`
- [x] `python main.py quality`
- [x] `python main.py features`
- [x] `python main.py pipeline`
- [x] `python main.py leak`
- [x] `python main.py check`

主编已复跑 quality/pipeline/features/leak/check/pytest/ruff/format；`compileall`、`table` 与 `quarto render` 仍需复核。复跑前不签完整“代码可运行”。

## 文档

- [x] 《全书方案》§4.2 旧编号已同步（第 30 章、前置 27–29、后续 31–36/P1）
- [x] 《内容规范》规则 5 旧编号已同步（评估 29、特征与数据卡 28、误差分析 29）
- [x] 任务书 §16 记录 9 条裁决
- [x] 案例圣经 §6.9 与变更记录
- [x] 第 28 章正文已起草并加入 `book/_quarto.yml`
- [x] 3 组 6 个 SVG 已落 `book/assets/images/ch28/`
- [ ] `quarto render` 后浅/深色图与图注/锚点检查（未跑）
- [x] `GLOSSARY.md` / `DEPENDENCIES.md` 已更新（待审）
