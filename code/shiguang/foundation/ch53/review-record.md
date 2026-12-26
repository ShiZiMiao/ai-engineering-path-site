# 第 17 章代码审查记录（review-record）

> 范围：`code/shiguang/foundation/ch53/` 的生成、编码器、InfoNCE、训练、评估、泄漏对照与测试。
> 状态：**AI 起草，静态审查完成；本环境未执行，工程门待调度方实跑**。未跑项见 `RUNS.md`，不签“测试全绿”。

## 1. 实现摘要

- `data.py`：400 条合成商品 / 100 族 / 4 条每族；4 品类各 25 族；80 主 + 20 配件；20 组易混对；按族 60/20/20；item 级切分仅供泄漏对照。
- `text.py`：NFKC + 小写 + 去标点；字符级词表；字符 n-gram Jaccard；`title`+`desc` 拼接。
- `encoder.py`：`nn.Embedding(64)` + masked mean + L2；`pool` 暴露归一化前向量。
- `losses.py`：InfoNCE；按 `family_id` 屏蔽同族负样本；支持附加难负样本。
- `toy.py`：6 条文本 / 3 族 / 120 步，打印 loss 与 6×6 相似度矩阵。
- `train.py`：正对 6/族；批内负样本 + 可选难负样本；Adam；val Recall@1 早停；保存/加载。
- `evaluate.py`：族命中 Recall@1/5、MRR；分组；badcase。
- `baseline.py`：解析随机、未训练 mean pooling、字符 n-gram 词面基线。
- `leak.py`：family 级 vs item 级切分。
- `main.py`：data/demo/baseline/train/eval/leak/all。

## 2. 静态审查

- [x] 数据计数与 §6.21 一致：400/100/4；25 族/品类；80 主 + 20 配件；20 对；60/20/20；360 正对；80 查询/79 候选/3 正样本。
- [x] 模型输入只读 `title`/`desc`；训练不读 `category`/`condition`/`is_accessory`/`confusable_with`。
- [x] 同族负样本按 `family_id` 屏蔽；正样本索引在候选前 B 个。
- [x] 评估排除自身；test 只评估一次；词面基线在同一 test 族。
- [x] `requirements.txt` 只有 torch/pytest/ruff；L3 另列。
- [x] 不联网、不下载模型、无密钥/PII。
- [x] 不实现 ANN/向量库/混合/rerank/RAG/CLIP。

## 3. 未验证

- 工程门（`python -m pytest`/`ruff`/`format`/`compileall`）**待调度方实跑**；本环境未执行，不签“已通过”。
- `torch==2.15.0+cpu` 在 Linux CI 的安装与运行未验证。
- demo/toy/表 17.4 已有调度方 2026-12-15 读数；`errors.csv` 是旧字段、`leak.csv` 是旧口径，均不可用于新结论；新代码待复跑覆盖。
- L3 预训练零样本对照未跑；model ID/revision/许可证未在本轮核对。
- macOS/Linux 运行未验证。

## 4. 已知边界

- 字符袋 + mean pooling 不是预训练语义模型；不能外推到真实平台/模型。
- 400 条合成商品、20 族/80 条 test；不报显著性、不写“效果更好”。
- `family_id` 是构造标签；真实商品同款边界更模糊，存在假负例。
- 词面基线较弱；训练模型超过它不等于“语义模型一定更好”。

## 5. 第 2 轮修改（2026-12-15）

- `train_model(..., evaluate_test=False)` 默认不评估 test；`train` 只到 val，`eval` 跑一次 test；`leak` 显式 `evaluate_test=True`，标为独立诊断。
- `pyproject.toml` 加 `pythonpath = ["."]`；测试命令统一为 `python -m pytest`。
- `requirements-l3.txt` 不再固定 `transformers==4.57.1`（受 PYSEC-2025-217/218 影响）；README/CONTRAST 要求装修补版本并记录实际版本。
- `test_losses.py` 改为与均匀损失 `log(3)` 比较，去掉对特定数值下界的依赖。
- demo 增加 4 维向量输出；正文 §2 增补构造的 4 维示意向量，供必做 1 手算。
- 工程门口径统一为“待调度方实跑”。

## 6. 第 3 轮修改（2026-12-15）

- `leak.py` 改为同一 family test 池（80 查询/79 候选/3 正样本）评估 family/item，并报 all/seen；旧 `leak.csv` 标 `results/LEAK_NOTE.md`。
- `evaluate.metrics_for_queries` 跳过无同族正样本的查询并记 `no_positive_queries`；`group_metrics` 固定全 test 候选池，只筛查询。
- `error_rows` 增加 `correct_best_score`/`correct_rank`/`correct_best_id`，默认导出全部 top-1 错例；旧 `errors.csv` 标 `results/ERRORS_NOTE.md`。
- `main.py` 的 `all --smoke` 将 leak 写到 `results/smoke/leak.csv`；演示不再打印 vectors。
- `test_losses.py` 用明显更难的 false-negative 候选验证 mask，断言 masked 比 unmasked 低 0.5 以上。
- `error_rows` 增加 `query_category`/`top1_category`；`leak` 只输出 all/seen，正文不再写 unseen。
