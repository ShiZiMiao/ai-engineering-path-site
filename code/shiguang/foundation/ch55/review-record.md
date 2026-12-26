# Review Record（代码目录摘要）：第 19 章

完整记录见仓库根 `review-record/chl19.md`。本文件只保留代码相关状态。

## 意图

实现第 19 章的可运行教学代码：合成图文数据、SmallCNN/SmallViT 编码器、对称 InfoNCE、零样本、属性/线性探测、confound 消融、OCR-lite、P3 `eval.py`。

## 改动

- `data.py`：480 张主集 / 108 张 OCR / confound 变体；PNG + CSV + summary。
- `clip.py`：双塔、对称 InfoNCE、训练、图文检索、零样本。
- `attrs.py`：逐维/联合属性表、混淆、线性探测、confound 对照。
- `ocr.py`：检测→切分→5×7 模板匹配；旋转/模糊/对比度退化。
- `eval.py`：加载 `artifacts/` 三件套，输出属性表。
- `main.py`：data/train/zeroshot/attrs/confound/ocr/all；`--smoke` 写 `results/smoke/`。
- `tests/`：数据计数、confound、OCR 切分、文本编码、对称损失、clean OCR、Recall@k。

## 我跑了什么

模型命令由调度方实跑，读数在 `results/`（OCR clean-only 0.2222；confound 3× 1.0/0.0）；本会话未获得 Python/pytest/ruff/compileall 执行权限，工程门以调度方记录为准。静态核对见 `CHECKLIST.md`。

## 结论

主编审核与读者试读通过；代码与读数已收敛。工程门（ruff/format/compileall/pytest/CI）本会话未重复执行，不写“已通过”。
