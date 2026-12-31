# Review record：第 22 章实验档案审计器

## 意图

给“复盘”章一个可运行的最小实践：读三份构造实验档案，检查证据链、数据质量、成本口径与结论强度，生成一页报告骨架；不训练模型、不调用 API、不自动写结论。

## 改动

- 新增 `code/shiguang/foundation/ch58/`：`common.py`、`archive.py`、`inventory.py`、`quality.py`、`cost.py`、`claims.py`、`report.py`、`main.py`。
- 新增 `configs/rates.example.json`（全 `null`）、`tests/test_audit.py`、`SCHEMA.md`、`README.md`、`CHECKLIST.md`、本文件、`requirements.txt`、`pyproject.toml`。
- 三份构造档案由 `archive.py` 运行时生成，不提交数据二进制；`gen_seed=2201`。
- 未改 `code/shiguang/foundation/ch22/`（基础上第 22 章可视化），未改第 20/21 章代码。

## 我跑了什么

- 本环境未执行 Python；以下均由**调度方实跑**，未跑项标“待调度方实跑”：`python main.py all`、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`。
- 已做的静态检查：逐文件核对字段名、配置/来源路径、级别顺序、成本单位、报告占位；图像 `path` 是逻辑路径，不生成 PNG；用任务书与案例圣经的构造设定核对计数。

## 我查了什么

- **正确性**：六个动作的入口与依赖；`claims.py` 对 8 条 claim 的分级规则；`cost.py` 的同阶段单位检查与共享成本重复计；`quality.py` 的重复/泄漏/覆盖/一致性/许可。
- **边界**：p2/p3/diffusion 的构造缺陷是否与正文表一致；报告是否只填证据与占位；是否出现金额/单价。
- **依赖**：运行时只用标准库；pytest/ruff 仅在开发依赖。
- **安全/隐私**：无密钥、无 API、无真实商品/个人信息；合成数据。
- **性能**：数据量 60/150/600 行，O(n²) 近重复检查在秒级。

## 发现

- p2 的完全重复按“多余行”计数（8 条），不是“涉及行”（14 条）；正文与 `quality.py` 用前者。
- p3 的 kappa 读标注摘要（0.61），raw agreement 从标注表重算（0.8222）；本章不重算 kappa，避免把第 14 章的方法再讲一遍。
- p3 的 test gold 9.36 人时同时出现在 `labeling` 与 `evaluation`，`cost.py` 用 `(unit, value, source)` 判共享重复。
- diffusion 的 train 不含“书”类，val/test 只含“书”类；这是覆盖缺口，不是泄漏。
- 三个 `run.json#config` 均指向档案内 `config.json`；`inventory` 会检查该路径是否存在。
- 成本数值是本章档案自有值，不复用第 20/21 章读数；`extra` 字段单列 OCR 文字核对。
- `claims` 除文件/键存在外，还比较 `expected_value`、`n`、`split`、`seed` 与 baseline；数值改错会降级/未验证。
- 旧 `archive/`/`results/` 仍在磁盘但已加入 `.gitignore`；交付前由调度方删除，或跑 `python main.py all` 重建覆盖，旧报告不作为当前结果。
- 报告中的 `<待人工填写>` 不能由脚本补；这是本章“不自动写结论”的边界。

## 结论

接受代码结构；**运行结果待调度方实跑**。若实跑后计数与正文/§6.26 不一致，以实跑结果为准，并同步正文、数据卡与案例圣经。

## 残余风险

- 本环境未在 Python 3.12 实跑；调度方实跑前，可能有导入/路径/格式化问题。
- 近重复阈值 0.8 对中文短文本敏感；若复跑后近重复对数不是 2，需调文本或阈值，并同步正文。
- p3 的 kappa 是摘要值，不是本章复算值；读者若换标注表，需按第 14 章重算。
- 成本只做单位/口径检查，不做货币换算；这不是财务核算。
