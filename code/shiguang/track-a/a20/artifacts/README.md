# 构造示例工件导读

> 构造示例文件：本目录全部文件都是 A20 夹具的证据位置演示，**不是真实项目读数或平台记录，不是数据集，不进入案例圣经**；字段与数值均为示例参数，不构成招聘、面试或就业结论。

## run

在 `code/shiguang/track-a/a20/` 目录按 README 建 venv、装 `requirements.txt` 后，依次跑 `python main.py bullets`、`star`、`followups`、`summary`、`check`；预期 `bullets` 与 `followups` 有 `unverified` 项记 `skip`，`star` 为 `ok`。

## commands

本地复现步骤：`python main.py bullets`、`python main.py star`、`python main.py followups`、`python main.py summary`；读 JSON 的 `status`、`passed`、`failed`、`skipped` 字段与退出码。不联网、不调用任何平台 API。
