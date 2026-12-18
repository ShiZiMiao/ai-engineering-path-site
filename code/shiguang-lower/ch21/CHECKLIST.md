# CHECKLIST：第 21 章工程门

- [ ] 工程门（`ruff`/`format`/`compileall`/`pytest`/`quarto`/CI）：**待调度方实跑**；本清单不写“已通过”。
- [ ] `python main.py data` 退出码 0；`results/summary.json` 为 24 组合/1,200 图/900-150-150。
- [ ] `python main.py forward` 退出码 0；`results/samples/forward.png` 有 5 帧加噪条。
- [ ] `python main.py train --seed 2103` 退出码 0；默认 `artifacts/model.pt`、`results/train.json`、`results/train_history.csv`、`results/loss_curve.png` 存在。
- [ ] `python main.py train --all-null --epochs 30 --max-steps 300 --run-name l1` 退出码 0；L1 空条件路径写 `artifacts/l1`/`results/l1`。
- [ ] `python main.py classify --seed 2102` 退出码 0；`results/classifier.json` 有真实 val 每维准确率/混淆矩阵。
- [ ] `python main.py sample --n 16`、`cond`、`cfg` 退出码 0；`results/samples/` 有 PNG；L1 `sample --run-name l1` 写 `results/l1/samples/`。
- [ ] `python main.py eval --split val --cfg 1` 退出码 0；条件 vs 无条件、唯一组合/熵写入 JSON/CSV。
- [ ] `python main.py eval --split test --cfg 1` 只跑一次；本机未跑，未参与调参。
- [ ] `python main.py cost --steps 200` 退出码 0；记录 CPU 秒/16 张、秒/步、每千张外推、峰值 RSS。
- [ ] `python main.py all --smoke` 退出码 0；smoke 不覆盖主读数。
- [ ] `ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`pytest` 通过。
- [ ] README 的安装/运行命令可复跑；无密钥；CPU-only；无网络依赖。
- [ ] DATA_CARD/MODEL_CARD/RUNS 与 §6.25 的计数/seed 一致。
- [ ] 未跑项标“待调度方实跑/未验证”；不把未跑写成通过。
