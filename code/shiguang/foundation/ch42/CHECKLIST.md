# 第 42 章工程门清单

> 复核状态：**L2 工程门已由调度方本机实跑（2026-12-14）**。`ruff check`、
> `ruff format --check`、`python -m compileall -q .`、`python -m pytest -q`、
> `shapes`/`smoke`/`baseline`/`train --test` 均通过；CI 未实跑，
> Linux/macOS 未验证。CI 未跑项在 review record 中单列。

## 结构

- [x] 正文 `book/foundation-lower/06-cnn.qmd`；H1 为
      `# 第 6 章 CNN 与视觉任务 {.unnumbered}`。
- [x] 8 个编号 H2 + 1 个 unnumbered 章末块。
- [x] 章首前置/设备/读法/目标/产出物/本章问题/下一章问题齐全。
- [x] 图 6.1–6.3 为 light/dark 成对 SVG；图 6.4 为 Mermaid。
- [x] 表 6.1–6.5 有 caption/ID；跨章引用无悬空。

## 代码

- [x] `ruff check .` 通过（主编复核）。
- [x] `ruff format --check .` 通过（主编复核）。
- [x] `python -m compileall -q .` 通过（2026-12-14 本机实跑，退出码 0）。
- [x] `python -m pytest -q` 通过（主编复核）；`tests/test_practice.py` 为 skip。
- [x] `python main.py` 可启动（主编复核）。
- [x] `python main.py shapes` 打印参数 `6243/196867`，断言通过（主编复核）。
- [x] `python main.py smoke` PASS（主编复核）。
- [x] 训练命令 CPU 可跑；`--test` 只读一次 test（主编复核）。
- [x] test loss/acc/per-class/混淆矩阵已记录（主编复核：loss=0.3255；acc=0.989；per_class=[0.9778,1.0,0.9889]；matrix=[[88,0,2],[0,90,0],[0,1,89]]）。
- [x] requirements 锁 CPU torch；pyproject 不重复声明 torch；无 torchvision 依赖。
- [x] 没有 GPU/API 假结论；没有编造 accuracy。

## 数据

- [x] 合成图 900 张、三类、360/270/270；`data_seed=606`、`split_seed=17`。
- [x] 增强只在 train；val/test identity。
- [x] `DATA_NOTES.md` 写来源、许可、字段、缺失、生成脚本、seed、无个人信息。
- [x] 不建数据卡/模型卡；不写 P3 的 300 张标注集/标注一致性/成本曲线。
- [x] 正文标“构造示例/合成数据”，图注标“不是真实商品照片”。

## 文档

- [x] README 5 分钟可跑通；命令与预期输出一致（2026-12-14 本机逐条实跑：MLP `0.464/0.519/11`、CNN `0.967/0.967/8`、`train --test` 混淆矩阵）。
- [x] `book/_quarto.yml` 加本章预览。
- [x] `DEPENDENCIES.md`、`GLOSSARY.md`、`STYLE.md` 同步。
- [x] `review-record/chl06.md` + 代码目录 `review-record.md`。
- [x] `.github/workflows/ch42.yml` 存在；未实跑则写“未验证”。
- [x] `book/_quarto-publish.yml`、`published.txt` 未在本轮修改。
