# 作品集仓库 README（构造示例）

> 构造示例文件：仅用于 A19 夹具演示，不是平台上线记录、用户反馈或招聘材料；不是数据集，不进入案例圣经。

## run

从 `code/shiguang/track-a/a19` 目录执行（本文件不是真实项目根，只作证据位置示例）：

```powershell
python main.py checklist
python main.py retro
python main.py claims
python main.py portfolio
python main.py summary
```

预期：`checklist`/`retro`/`portfolio` 正常夹具 `status="ok"`、退出 0；`claims` 与 `summary` 为 `ok_with_skip`、退出 1。

## commands

本地复现步骤：按 README 建 venv、装 `requirements.txt` 后依次跑上面五条命令，读出 `status` 与退出码；不联网、不调用平台 API。
