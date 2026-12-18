# 第 16 章实验协议（TESTTIME）

> 本文件记录“测试时计算”实验的口径。它是教学协议，不是模型评测标准，也不是对外榜单。

## 1. 题池

- 48 道演示题，`Q1601`–`Q1648`；16 易/16 中/16 难；`seed=1601`。
- 1/3/5 步定价题；题面与答案由 `tasks.py` 重算。
- 不划 train/test；不称测试集、评测集或 benchmark。
- 题池是合成数据；边界见 `DATA_CARD.md` 与 `docs/case-shiguang.md` §6.20。

## 2. 策略

| 策略 | 做法 | token 估算 |
|---|---|---|
| direct | 一次给答案 | 88 |
| cot | 按步骤写，再给答案 | 80 + 40×步数 + 8 |
| sc | 采样 N 条 CoT，对答案投票 | N × cot |
| best-of-rule | 采样 N 条，用 oracle 规则验证器选 | N × cot |
| best-of-model | 采样 N 条，用噪声验证器选 | N × (cot + 30) |
| long-cot | 固定更长思考预算 | 80 + 400 + 8 |

## 3. 指标

- `pass@N`：N 条里至少一条正确；是 oracle 上界，不是可直接部署的指标。
- `maj@N`：N 条最终答案多数投票正确；需要答案可归一化。
- `best-of-N`：验证器选中的那条是否正确。
- token/题、成本/题、串行延迟（N 倍）与并行延迟（N/并发）。
- 48 题上的比例区间标“模拟抽样波动”，不外推到真实模型。

## 4. 种子

- 题池：`seed=1601`。
- 采样：`sample_seed=1602`。
- 验证器噪声：每题 `seed=verifier_seed+task_index`（默认 `1603+index`），避免同一串随机数在题目间复用。
- 改参数或实现要重跑，并在 `RUNS.md` 记录。

## 5. 复跑步骤

```powershell
python main.py data
python main.py cot
python main.py sc --n 1,2,4,8,16
python main.py verify --n 8 --difficulty hard
python main.py budget
python main.py sweep
python main.py all --smoke
```

`all --smoke` 供 CI 使用；完整 N 扫描用 `sc`/`sweep`。`--difficulty hard` 只跑 16 道 hard 题；`verify` 默认 N=8 容易饱和，调小 N 更容易看到验证器差异。

### 5.1 配对差值区间

同一批题上比较策略 A 与 B，按题配对：

```text
d_i = 1[A 在第 i 题对] − 1[B 在第 i 题对]
mean_d = sum(d_i) / n
se = sd(d_i) / sqrt(n)
95% CI = mean_d ± 1.96 × se
```

`n=48`（或 hard 的 16 题）区间会很宽；只报方向，不用它给模型排序。报告时写清 A/B 是哪种策略、N、difficulty、seed 与样本数。

## 6. 成本口径

- API 示例：输入/输出分别按元/1M token 计价。
- 本地示例：机时价（元/小时）÷ (3600 × tokens/s) × 输出 token；不含 prefill、排队和空转。
- 价格是 `configs/cost.example.json` 的示例参数（单位：元），不是任何厂商报价；结论只对“这组参数/这个量级”成立。

## 7. 边界

- 模拟器不是真实 LLM；`RuleVerifier` 是 oracle/上界，不可部署。
- `best-of-N = pass@N` 只在二值判定、无弃权、答案归一化正确时成立。
- 48 题只够看方向，不足以排序真实模型。
- 不写模型名、版本、榜单或价格；L3 真实模型观察只记录输出/token/对错，不报准确率。
