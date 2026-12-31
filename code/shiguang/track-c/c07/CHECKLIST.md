# C7 CHECKLIST

- [ ] `py -3.12 -m venv .venv` 建环境并激活（待调度方实跑）
- [ ] `python -m pip install -r requirements.txt`（待调度方实跑；pytest 9.0.3 / ruff 0.14.0）
- [ ] `python main.py check` → `check ok`
- [ ] `python main.py ledger --config configs/7b_bf16_adam.json` → `model_state_gb=112.0`
- [ ] `python main.py ledger --config configs/7b_bf16_adam.json --zero 1/2/3 --gpus 8` → 38.5 / 26.25 / 14.0
- [ ] `python main.py ledger --config configs/7b_lora.json --trainable lora` → 基座 14.0 + 可训练状态 1.12 = 15.12
- [ ] `python main.py compare --config configs/7b_bf16_adam.json --gpus 8 --card-gb 24` → ZeRO-3/TP8/PP 组合过线
- [ ] `python main.py plan --fixture fixtures/plan_ok.json` → status=ok，退出码 0
- [ ] `python main.py plan --fixture fixtures/plan_defects.json` → status=fail，退出码 1（每个缺陷候选只触发一条，含 `c_unknown_strategy:strategy_valid`）
- [ ] `python main.py plan --fixture fixtures/plan_defects_tp_intermediate.json` → status=fail，退出码 1（仅 `tp_intermediate_divisible`）
- [ ] `python main.py figures` → `book/track-c/assets/images/c07/` 4 个 SVG
- [ ] `pytest`（待回填 passed/skipped；预计 17 passed, 4 skipped）
- [ ] `ruff check .`、`ruff format --check .`、`python -m compileall -q .`（待调度方实跑）
- [ ] `quarto render book/track-c` 本地预览与双主题显隐（待调度方实跑）
- [x] 未验证项如实标注（真实多卡、NCCL、DeepSpeed、FSDP、Megatron、GPU 环境、macOS/Linux/CI）
