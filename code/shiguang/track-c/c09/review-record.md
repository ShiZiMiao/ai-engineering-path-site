# C9 AI 生成代码审查记录（review-record）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。`cpt` 是 toy 计数模型，只做机制演示；`longctx` 全部为 `estimated` 纸面估算。

## 1. 意图与改动范围

- 新建 `code/shiguang/track-c/c09/`：`mixture.py`、`cpt.py`、`longctx.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`、`tests/test_c09.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新建 `book/track-c/09-data-mix-continued-pretraining.qmd`。
- 新建 `book/track-c/assets/images/c09/` 下 2 对浅/深 SVG（`fig-c09-1-cpt-loop-{light,dark}.svg`、`fig-c09-2-longctx-{light,dark}.svg`）。
- 追加 `book/track-c/_quarto.yml` 的 `chapters`（只本章，供本地预览）。
- 未改任务书、其他章、`book/common/`、主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`、`docs/case-shiguang.md`、定稿文档、`docs/AI工程之路-C侧GPU资源表.md`。

## 2. 跑过什么 / 未跑什么

- **试读/复核实跑**：`python main.py check`、`mix`（正常/缺陷）、`cpt`（无回放/有回放）、`longctx`（正常/缺陷）已由读者试读与复核实跑，结果与正文预期一致（见 `RUNS.md`）。
- **待调度方实跑**：`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`python main.py figures`、`quarto render book/track-c`、`cpt_config_bad` 与缺参退 2 场景。
- **已做**：人工核对夹具 JSON 与代码字段、逐条对照 README/正文/测试三处的命令、字段名与退出码口径；核对示例数值的量级关系（`mix_ok` 权重和 1 且等于两阶段按 `share` 汇总后的权重、`longctx_ok` factor=8 与 32768/4096 一致、分桶和 1）；只读 `book/track-c/08-pretraining-data-engineering.qmd` 章末问题与 README/测试风格先例。

## 3. 查了什么（文档—代码接口一致性）

| 接口点 | 正文/README | 代码 | 一致性 |
|---|---|---|---|
| `mix` 必需 `--tokens/--temperature/--max-epochs/--seed` | 正文 §8、README §2 | `main.py` argparse `required=True` | 一致 |
| `mix` 输出归一化权重、`temperature_weight`、`effective_epochs`、阶段 tokens、`failed`/`warnings`/`assumptions`/`unverified` | 正文 §2–§3、README §2 | `mixture.py` | 一致 |
| `mix_bad` 失败项 `weights_not_normalized`/`stage_shares_not_normalized`/`oversampling:domain_c` | 正文 §8、README §2 | `mixture.py` | 一致 |
| `cpt` 输出 `model_kind="toy_counting_model"`、`not_transformer=true`、`before/after/delta/forgetting_delta` | 正文 §4–§5、README §2 | `cpt.py` | 一致 |
| `cpt` 必填 `replay_ratio/steps/decay/seed`，缺参/越界退 2 | 正文 §8、README §2 | `cpt.py::validate_config`、`main.py` | 一致 |
| `longctx` 输出 `estimated=true`、`selected`/`compare`/`attention_pairs`/`est_kv_memory_gb`/`buckets`/`assumptions` | 正文 §6、README §2 | `longctx.py` | 一致 |
| `longctx_bad` 失败项与 `factor` 一致性检查 | 正文 §6、§8、README §2 | `longctx.py` | 一致 |
| 统一退出码：`ok`→0，`fail`→1，参数错误→2（stderr `error:`） | 正文 §8、README §2 | `main.py::_emit`、`_Parser.error` | 一致 |

## 4. 发现与残余风险

- 运行命令已由试读/复核实跑并与正文一致；工程门（`pytest`/`ruff`/`format`/`compileall`/`quarto`）待调度方实跑（若 `cpt` 在修改后的夹具上“无回放通用探针 loss 变差、回放减轻”有偏差，应调整夹具步数/衰减并在 `RUNS.md` 如实记录）。
- `cpt` 是字符级 bigram 计数模型，不是 transformer；loss 只反映夹具文本，不代表真实 CPT 效果。
- `longctx` 的 O(T²) 对数与 KV 估算为纸面量级，系数写在 `assumptions`；不是任何模型的实测显存。
- `mix` 的 `seeded_draw_check` 是 1000 次抽样核对，不是训练结果。
- `mix` 已改为“阶段按 `share` 汇总为领域预期 token”的单一口径：`domains` 权重是总览，与阶段汇总权重不一致判 `stage_weights_align_domains`；过采样只按汇总有效轮次检查。
- 未读取/未生成/未修改 §6.35 `manifest.json`；未访问服务器、未使用 GPU。

## 5. 结论

- 第 1 轮审核修改：修正过拟合回链章号（基础册第 41/48 章）；`domains.jsonl` 的 `probe_heldout` 文本改为与 `general`/`target_train` 逐字不重叠并在 `cpt.load_corpus` 加重叠检查；正文/README/术语表/清单移除内部主机名与内部资源表名；SVG 与 `make_figures.py` 移除 `§6.35`/簇编号等内部引用；修正阶段份额与阶段缺失的错误描述、阶段计划写在 `stages` 字段；`cpt_config.json` 字段范围与 `decay` 语义讲清；补 `长上下文训练`/`长程依赖`/`per-domain` 首次定义；论文条目改为完整标题 + 作者 + 年份 + 链接；移除禁用术语；§2/§4 命令补 `cd` 入口；必做 2 提醒复制 `out/` 副本；离线说明区分运行命令与开发依赖。
- 第 2 轮审核修改：必做 2 改为两段修复实验（只修阶段份额仍 `fail`，说明剩余 `weights_not_normalized`/`oversampling:domain_c`；再修到判 `ok` 且满足 `stage_weights_align_domains`）；`mixture.py` 把领域 `expected_tokens`/`effective_epochs` 改为各阶段按 `share` 汇总的单一口径并新增 `stage_weights_align_domains`，`mix_ok.json` 权重对齐（0.55/0.246/0.116/0.088）；§6/§7 命令块去掉重复 `cd` 改为注释提示；设备/算力声明与 L2 验收统一“运行命令离线可跑、工程门首次安装需联网一次、纯离线可标未运行”；`RUNS.md`/`review-record.md`/`CHECKLIST.md` 回填试读实跑结果，删掉“命令执行被拒绝/未运行”的矛盾表述。
- 第 3 轮审核修改：§2 token 预算与核心片段改为“各阶段按 `share` 汇总”口径，说明 `domains` 行 `temperature_weight` 是阶段汇总占比（阶段行是阶段内温度采样）；必做 2 步骤①改为三项失败（含 `stage_weights_align_domains`），步骤②明确要改阶段里的 `domain_c` 权重并同步 `domains` 或改用 `unique_tokens`；L2 验收与必做 8 恢复“工程门四门通过才算完成 L2 工程门（离线先标待补跑）”；`assumptions` 改为五条；L2 层级说明补“不含 §8 L3”；§8 表前说明改为“表题已统一标注”；章末删重复句；`main.py check`/`tests/test_c09.py` 补 `stage_weights_align_domains` 与重叠语料负例（`fixtures/domains_overlap.jsonl`）；`GLOSSARY.md` 补“长程依赖”；README/RUNS 同步三项失败与阶段汇总口径；`CHECKLIST.md` 区分 `check` 已实跑与工程门待调度方。
- 代码与文档接口一致，数据边界与五条裁决口径一致。
- 运行命令（`check`/`mix`/`cpt`/`longctx`）已由试读/复核实跑；工程门（`pytest`/`ruff`/`compileall`/`quarto render`）待调度方实跑并回填 `RUNS.md` 与本节。
- 正文计数（grep 统计）：全文 8,928、章首 532、代码块约 139、正文约 8,257 CJK（目标 8,000 / 上限 8,300）。
