# b01 构造双标表说明

> **构造示例/测试夹具，不是数据集；不用于业务读数/不作为验收标准答案。**

- 文件：`constructed_double_label.csv`，16 行二分类双标，列 `row,rater1,rater2`。
- 标注员：甲/乙（`rater1`/`rater2`），不使用 `A1/A2`，不使用任何已登记 ID 前缀。
- 用途：B1 练习 4 计算 raw agreement 与 Cohen's kappa（可用公共源 `python main.py kappa --pairs ...`），演示仲裁规则与“高 raw agreement、kappa 仍要扣碰巧一致”的读法。
- 边界：不是 §6.24 标注集，不引用 §6.24 读数；不写入任何 `summary.json`；不作为验收标准答案；不进 `docs/case-shiguang.md`。
