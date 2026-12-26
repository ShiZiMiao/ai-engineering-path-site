# TRIAL 示例（构造，不是建议）

> 构造示例：用书内替代动作 B（第 35 章的错误切片），展示 `TRIAL.md` 填起来长什么样。命令与路径按书内参考实现写，读数仅作示例。

## 方向与动作

- 方向：B 算法工程
- 动作：在 `code/shiguang/foundation/ch35` 跑 `python main.py errors`，选「高价位段」切片 + 一个 badcase

## 命令与产物

```text
cd code/shiguang/foundation/ch35
python main.py errors
```

产物：`reports/errors.json`、切片表（价位段 × n / MAE / 差值）。

## 耗时

约 40 分钟（含读 README 与找切片字段）。

## 一个具体卡点

「高价位段」切片 n=58，MAE 差值的 95% 区间跨 0；能看出方向，但不能下「显著更差」的结论，需要补区间或扩大样本。

## 三个信号

- 时间：40 分钟可接受；
- 卡点：卡在统计判断，不是环境；
- 想不想继续：想，愿意补第 25 章的区间方法。

## 结论

继续 B；下一步补第 25 章的 bootstrap 区间，再决定是否把「高价位段」写进 P1 的误差分析。
