# C0 CHECKLIST

- [x] `py -3.12 -m venv .venv` 建环境并激活（调度方用仓库 `.venv` 复跑）
- [ ] `python -m pip install -r requirements.txt`（干净环境重装未验证；当前实跑环境版本已回填 requirements：numpy 2.5.5 / matplotlib 3.11.2 / pytest 9.2.0 / ruff 0.17.1）
- [x] `python main.py matrices`：`cross_entropy(y=0)=0.3412`、`dL/dz=[-0.2891,0.2891]`、`dL/dx=[0.5781,0.5781]`、MSE `loss=1.96`、`grad_w=[-2.8,-5.6] grad_b=-2.80`
- [x] `python main.py gradcheck`：`max_error=1.364e-11`、`1.940e-11`（`h=1e-05`）
- [x] `python main.py spectrum`：`singular_values=[4,2]`、`cond(A)=2.0`、`Hessian eig=[2,10]`、`cond(H)=5.0`、`lora ratio=0.015625`
- [x] `python main.py constraints`：凸性 `True/True/False/False/True`；拉格朗日 `x=0.5, y=0.5, lam=-1.0, f=0.5`
- [x] `python main.py sgd`：`full_grad=-5.7468`，`batch=16 mean=-5.9515 std=2.2454 theoretical=2.1794`
- [x] `python main.py softmax`：朴素 `nan`、稳定 `[0.09,0.2447,0.6652]`、`LSE=1002.4076`；precision 输出 `2048.0`/`100000000.0`
- [x] `python main.py kl`：`KL(p||q)=1.1457`、`KL(q||p)=1.3627`、`H(p)=0.3944`、`H(p,q)=1.5401`
- [x] `python main.py figures`：仓库内运行写入 `book/track-c/assets/images/c0/`（4 个 SVG，浅/深各两张；19:30 实跑生成，浅/深配色不同）
- [x] `python main.py check`：`check ok`
- [x] `pytest`：`16 passed, 8 skipped`（含 `figures_output_dir` 3 条测试）
- [x] `ruff check .`（All checks passed!）与 `ruff format --check .`（13 files already formatted）通过
- [x] `python -m compileall -q .` 通过（退出码 0）
- [x] `exports/` 不进 Git；review record 已填
- [ ] 待调度方实跑：`quarto render book/track-c`（双主题与深浅图显隐）
- [x] 未验证项如实标注（macOS/Linux/CI/中文字体、书内 SVG 目检）
