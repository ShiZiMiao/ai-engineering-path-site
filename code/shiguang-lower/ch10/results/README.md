# results 目录说明

- `scaling.csv`：**部分反馈回填，不是完整运行结果**。`status=feedback_params_not_a_run`，
  `params` 已按当前 config 填（V=76、2 层、d_ff=4d），`val_ppl`/`elapsed_s` 为 `NA`；
  请在本机跑 `python main.py scaling --sizes 32,48,64,96` 覆盖。
- `mixture.csv`：试读反馈读数，未验证；不是写作环境实跑。
- `contamination.csv`：试读反馈读数，未验证；不是写作环境实跑。

环境、日期、commit 待调度方补；不要把本目录当“已通过”的证据。
