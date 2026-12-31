# 数据卡（构造示例）

> 构造示例文件：用于 A19 夹具的证据位置演示，不是真实数据集卡，不进入案例圣经。

## columns

| 字段 | 类型 | 说明 |
|---|---|---|
| `draft_id` | str | 草案标识（构造示例） |
| `event_id` | str | 事件标识（构造示例） |
| `decision` | str | `accept`/`edit`/`reject`（构造示例） |

## split

本例不做 train/dev/test 切分，不设 `split_seed`；只演示“数据卡与字段口径一致”的证据写法。
