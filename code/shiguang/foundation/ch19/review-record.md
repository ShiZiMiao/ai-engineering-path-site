# ch19 NumPy 参考实现 review record

## 意图

用第 4 章以来的 8 行商品表和一条教学合成价格序列，演示 ndarray、形状/轴、向量化、广播，以及“图像即矩阵”；给读者一个能跑、能改的最小参考实现。

## 改动

- 新建 `code/shiguang/foundation/ch19/`：`data.py`、`baseline.py`、`arrays.py`、`vectorize.py`、`broadcast.py`、`make_image.py`、`figure_19_3.svg`、`image_ops.py`、`main.py`、`practice.py`、`products.csv`、`tests/`。
- 新建 `README.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`；根 `.github/workflows/ch19.yml` 是本目录的 CI 入口。
- 不改 ch1–ch18；`products.csv` 从 ch18 复制，5 个字段不变。
- 100 万条价格是合成价格序列，按 `docs/case-shiguang.md` §6.2 登记；合成图是构造示例。

## 我跑了什么

- 本会话未获得 Python 执行权限；`pytest`、`ruff`、`compileall`、`main.py`、`make_image.py` 均未在本机运行。
- 已完成静态检查：文件齐全、导入关系、函数签名、测试断言中的确定性数值、README 命令与路径。
- 未运行 `quarto render` 的代码执行部分；章节渲染另见 `review-record/ch19.md`。

## 我查了什么

- 正确性（静态）：`axis=0/1` 的结果形状、`keepdims`、广播规则、灰度权重、`uint8` 溢出处理、视图/副本的切片行为。
- 测试：用固定小数组断言形状和值；随机数据只断言长度/范围/seed 复现，不断言具体随机值。`test_practice.py` 有 4 条练习测试，每条独立 skip；填完对应 TODO 后去掉该条 skip。
- 依赖：`numpy`、`pillow`、`pytest`、`ruff`；不引入 pandas/matplotlib/torch。
- 数据：7 个价格与 `products.csv` 一致；SP007 面议跳过；100 万条序列不落盘。
- 安全：无密钥、无网络、无真实个人信息、无外部图片。

## 发现

- 本机无法执行 Python，因此“代码可运行”只有静态依据；运行时结果待复跑。
- `requirements.txt` 的 NumPy/Pillow 已锁定为 `numpy==2.5.1`、`pillow==12.3.0`；本机未在章节目录复跑，版本兼容性待 CI/本机确认。
- `channel_means` 的两位小数可能因浮点四舍五入差 0.01；README 标了“约”。
- 书内图 19.3 是 `make_image.py --book-figure` 从 `figure_19_3.svg` 写出的示意图，不是逐像素的数组输出；PNG 单图由 `--out` 生成。

## 结论

参考实现结构完整，静态检查通过；运行时未验证。**待本机复跑后再签“测试全绿”。**

## 残余风险

- NumPy/Pillow 版本差异可能影响随机序列、PNG 模式和浮点四舍五入。
- Windows 优先；macOS/Linux/CI 未验证。
- 性能数字未测量，章节只写“本机量级”，不承诺倍率。
