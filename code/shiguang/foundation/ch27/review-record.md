# ch27 代码 review record

- 日期：2026-12-11
- 范围：`code/shiguang/foundation/ch27/` 参考实现
- 结论：代码已写；主编复跑发现 degree 9 在 72 个训练点上没有明显过拟合、原 `check` 失败；已把过拟合教具改为 degree 21，并删除 `check` 对选中次数的硬断言（seed 4 可能选 9）。**本机仍未运行**（Bash 对 Python 执行的权限未授予），不能签“工程完成”。

## 1. 意图

用一份合成的同型号键盘历史挂牌/成交样本，演示：

1. 样本/特征/标签与 X/y 形状；
2. 60/20/20 训练/验证/测试划分；
3. 多项式次数 0/1/3/9/21 的 train/val 损失与过拟合；
4. 用验证集选模型、测试集只报一次。

## 2. 改动

- `data.py`：`make_listings(n=120, seed=42)`；固定顺序先抽挂牌价、再抽噪声；`sold_price = clip(round(0.85×listed_price+noise), 30, 500)`。
- `split.py`：`split_indices`；余数归训练集；函数内校验划分是完整分区。
- `fit.py`：`minmax_fit`/`minmax_apply`（训练集拟合）、`design_matrix`、`fit_lstsq`、`predict`、`mse`。
- `main.py`：`table`/`split`/`fit`/`overfit`/`figures`/`check`；`check` 只断言趋势与结构，不写死损失值。
- `make_figures.py`：图 27.3 两联图；light/dark；PNG 进 `exports/`，SVG 进 `book/assets/images/ch27/`。
- `practice.py` + `tests/test_practice.py`：6 个 TODO + 2 个 L3 TODO，默认 skip。
- `tests/`：数据、划分、拟合、图、`main.py check`；共预期 18 passed + 8 skipped。

## 3. 我跑了什么

- 未运行 Python/pytest/ruff/compileall/matplotlib：本会话 Bash 对 `python`、`py -3.12`、`python -m pytest` 均返回“权限未授予”；只有 `python --version` 可执行（3.14.5，非 3.12）。
- 静态核对：文件、导入关系、函数签名、README 与任务书口径一致。
- 未运行 `main.py figures`；书内 `fig-27-3-overfitting-{light,dark}.svg` 当前是手绘概念图（0/1/21，24 个散点、曲线只是示意），不是 120 条样本的代码输出。

## 4. 我查了什么

- `data.py` 的 120 条、K0001–K0120、180–420、`clip [30,500]` 与案例圣经 §6.8 一致。
- `split_indices(120, 0.6, 0.2, 42)` 手算：val=24、test=24、train=72；`n=10` 为 6/2/2。
- `design_matrix(x, degree)` 列数 = degree+1；首列全 1。
- 完美预测 MSE=0；min-max 只用训练集拟合。
- 未使用 `polyfit`、sklearn、RMSE/MAE/Accuracy/P/R/F1；只点名最小二乘与第 28/29/30 章边界。

## 5. 发现

- **未验证（阻断工程门）**：pytest/ruff/format/compileall 未跑；`main.py check` 的 degree 21 断言（val 高于 degree 1）依赖 seed=42 的实际数值，未实跑确认；选中次数硬断言已删除，seed 4 不再因“选 9”失败。
- **未验证（图表门）**：`make_figures.py` 未跑；图 27.3 书内 SVG 是手写示意图，未由代码覆盖；中文字体缺字未检查。
- **未验证（CI/平台）**：macOS/Linux/CI 未跑；`requirements.txt` 版本未在本机安装验证。
- 代码层的已知简化：`minmax_apply` 允许验证/测试落在 [0,1] 外；degree 21 的验证损失可能很大，图上纵轴截断只影响显示，不影响数值。

## 6. 结论与残余风险

- 代码结构与口径按任务书写完；**工程门未过**，不能写“已验证”。
- 发布前必须：在 Python 3.12 环境安装依赖，跑 `table/split/fit/overfit/figures/check`、全量 pytest、ruff check/format、compileall；把实际输出补进 README；用 `main.py figures` 覆盖书内 2 个 SVG；检查 light/dark 与中文字体。
- 若 degree 21 的 val 损失没有高于 degree 1，先检查 seed/缩放/划分，不要改断言来“凑通过”。
