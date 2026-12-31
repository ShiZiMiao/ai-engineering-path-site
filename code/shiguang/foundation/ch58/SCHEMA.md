# 审计档案字段说明（SCHEMA）

本章的审计器读三份固定形状的构造档案。想把**自己的**实验接进来（选做 1），按下面的字段填一份，放在 `archive/<project>/`，然后跑 `inventory`、`quality`、`cost`、`claims`、`report`。不要先跑 `archive`，它会重建并覆盖同目录。

## 通用三卡

### `DATA_CARD.md`

至少六个二级标题：

```text
## 来源
## 许可
## 规模
## 切分
## seed
## 偏差
```

### `MODEL_CARD.md`

至少四个二级标题：

```text
## 用途
## 限制
## 评测
## 许可
```

### `RUNS.md`

写清 `run_id`、`command`、`seed`；读数是给人看的，机器读 `run.json`。

## 证据文件

### `run.json`

```json
{
  "run_id": "p2-2201-a",
  "command": "python main.py train --config config.json",
  "seed": 2201,
  "config": "config.json",
  "environment": "python 3.12; cpu"
}
```

`seed` 为空或缺失会被 `inventory` 标成 `run.json#seed`；`environment` 缺失同理；`config` 指向的文件不存在会被标成 `run.json#config:<路径>`。

### `config.json`

超参与数据/模型版本；`inventory` 会按 `run.json#config` 检查这个文件是否存在。

### `metrics.csv` 或 `metrics.json`

- `metrics.csv`：至少一列指标；有 `split` 列时，`inventory` 用它判断有没有 test。
- `metrics.json`：可以是 `{"split": "test", ...}`，也可以是 `{"routes": [{"name": "...", "joint_exact": 0.6, "split": "test"}]}`。

## `claims.json`

```json
{
  "claims": [
    {
      "claim_id": "P2-C1",
      "text": "结论原话",
      "claim_type": "reading",
      "claimed_level": "实测",
      "metric_file": "metrics.csv",
      "metric_key": "val_loss",
      "expected_value": 3.25,
      "split": "val",
      "n": 60,
      "seeds": [2201],
      "baseline": null,
      "same_protocol": false,
      "slices": ["epoch"],
      "scope": "本语料、本配置",
      "source_files": [
        "DATA_CARD.md",
        "MODEL_CARD.md",
        "run.json",
        "config.json",
        "metrics.csv"
      ]
    }
  ]
}
```

`claim_type`：

| 类型 | 含义 | 支持级别上限 |
|---|---|---|
| `reading` | 对一次读数的陈述 | 实测（缺 seed 只标“复跑未验证”） |
| `comparison` | A 与 B 的比较 | 受控对比（需基线、同评测集、同指标/切分、≥2 seed 或 seed 范围） |
| `generalization` | 超出本数据的推广 | 估算（有 test）；否则推测 |
| `quality` | 生成/标注质量 | 实测（有人工评测）；否则推测 |
| `cost` | 成本结论 | 实测/估算（看 basis） |

`source_files` 里任何文件缺失，`claims` 会把它记为缺口；`inventory` 还会要求每条 claim 至少有 `DATA_CARD.md`、`MODEL_CARD.md`、`run.json`、`run.json#config` 指向的配置和 `metric_file`，缺一即记缺口；指向 `test` 但档案没有 test 读数，也会记为缺口。

## `cost.json`

```json
{
  "entries": [
    {
      "stage": "training",
      "value": 96.40,
      "unit": "second",
      "basis": "measured",
      "source": "run.json",
      "shared": false,
      "extra": false
    }
  ]
}
```

- `stage`：`labeling`/`training`/`inference`/`evaluation`。
- `unit`：原生单位，如 `second`、`minute`、`person_hour`、`token`、`count`、`second_per_1000_tokens`、`second_per_batch`、`second_per_16_samples`、`second_per_step`、`second_per_1000_images`。
- `basis`：`measured` 或 `estimated`；`estimated` 必须给 `formula`。
- `shared`：共享成本（如 test gold）标 `true`；不要摊进单条路线。
- `extra`：额外成本（如 OCR 文字核对）标 `true`；与共享成本分开。
- 不填金额；费率模板在 `configs/rates.example.json`，全为 `null`。
- `results/cost.csv` 每行带 `rate_status`（通常为“未配置费率”）；主表不列单价。

## 项目专用表

| 项目 | 文件 | 用途 |
|---|---|---|
| `p2` | `corpus.csv` | `doc_id,text,split,license,source`；重复/泄漏/许可检查 |
| `p2` | `bench_log.csv` | `run_id,stage,value,unit`；推理成本原始记录 |
| `p3` | `items.csv` | `item_id,category,color,condition,split,has_text` |
| `p3` | `images.csv` | `image_id,item_id,split,path`；item 跨 split 检查 |
| `p3` | `annotation.csv` | `item_id,split,dimension,a1,a2,gold`；一致性与缺 gold 检查 |
| `p3` | `annotation_summary.json` | `reported_kappa`、`reported_raw_agreement`；本章读取摘要，不重算 kappa |
| `p3` | `annotation_log.csv` | `item_id,person_hour`；标注成本来源 |
| `p3` | `bench_log.csv` | `run_id,stage,value,unit`；推理成本原始记录 |
| `diffusion` | `images.csv` | `image_id,combo_id,category,color,background,split`；覆盖检查 |
| `diffusion` | `bench_log.csv` | `run_id,stage,value,unit`；推理成本原始记录 |

本章档案只生成 CSV/JSON/Markdown 元数据，不生成 PNG；`images.csv` 的 `path` 是逻辑路径，`quality` 的重复/许可检查只到元数据层，不检查像素、损坏或逐图内容重复。

如果自己的项目不是这三种形状，先复用最接近的项目表，或在 `quality.py` 加一个检查函数；不要伪造字段。
