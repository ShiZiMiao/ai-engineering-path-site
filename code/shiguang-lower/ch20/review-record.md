# Review Record（代码目录摘要）：第 20 章

完整记录见仓库根 `review-record/chl20.md`。本文件只保留代码相关状态。

## 意图

实现第 20 章 P3 的可运行教学代码：300 张合成图/120 item、构造 A1/A2 双标/仲裁/gold、手填/CNN/OCR/CNN+OCR 路线、成本账、数据卡/模型卡。

## 改动

- `data.py`：300 图/120 item/2–3 图/文字子集/seller 字段；按 item 72/24/24 切分。
- `annotate.py`：A1/A2 构造标注、逐维一致率/kappa、争议、仲裁、gold vs truth、标注人时；`--labelers` 两个 CSV（每位标注员一份，5 列）。
- `cnn.py`：多任务 CNN（3 卷积块 + GAP + 3 头）；默认单 seed，`--seeds` 支持多 seed；增强不用水平翻转；3-seed 本轮未跑。
- `ocr_route.py`：自包含 5×7 规则读字 + 白名单；只跑文字子集。
- `routes.py`：手填/CNN/OCR/CNN+OCR 对比；VLM 成本模型（不调用 API）。
- `metrics.py` / `cost.py` / `cards.py` / `main.py`：指标、成本、卡片、CLI。
- `tests/`：数据计数、切分、指标、标注、OCR、CNN 前向。
- `README.md` / `DATA_CARD.md` / `MODEL_CARD.md` / `RUNS.md` / `EVAL.md` / `FAILURES.md` / `CHECKLIST.md`。

## 我跑了什么

数据/结果已由调度方复跑；本会话尝试 ruff/compileall 被沙箱拒绝，工程门未在本会话执行。

## 结论

主编审核与读者试读通过，内容冻结；发布前复核见根 `review-record/chl20.md` §8。遗留：3-seed、seller CI/一致性、工程门/渲染。
