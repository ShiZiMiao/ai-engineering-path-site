# 第 60 章构造输出记录（教学夹具）

`v1.jsonl` / `v2.jsonl` 只记录**与 gold 不同**的案例；`eval_prompts.py` 对没有记录的
案例按 gold 生成“正确输出”。这样仓库里只保留失败与改动，方便对照。

这些是**构造输出**，不是真实模型输出，也不是平台真实工单。它们的用途是让
`python main.py eval --prompt v1|v2` 在不联网、不下载模型的情况下演示评测
流程；真实模型读数要用 `--live` 自己跑，并按“本机读数，随模型/版本/参数变化”
标注。

字段：`case_id`、`raw_output`。`raw_output` 可能是合法 JSON 字符串，也可能是
故意写的非 JSON 文本（用于演示解析失败）。

评测集与口径见 `../eval_set.jsonl` 与 `docs/case-shiguang.md` §6.28。
评测集为 40 条合成咨询，30 dev / 10 holdout，seed 2401；holdout 只做最终对照，
不参与 v1/v2 调参。
