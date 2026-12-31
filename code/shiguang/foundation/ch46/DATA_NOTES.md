# 第 46 章数据说明（DATA_NOTES）

> 这是教学合成语料的说明，不是正式数据卡；不登记为拾光集市平台数据。
> 正式数据卡/模型卡在第 47 章 P2 建。

## 1. 来源与生成

- 运行时由 `data.py` 生成，不下载、不联网、不读外部文件。
- 三个领域：`keyboard`、`earbud`、`cookware`；默认三领域等权，`make_corpus`
  也接受 `{"keyboard": 0.9, "earbud": 0.1, "cookware": 0.0}` 这类权重。
- 键盘文档沿用第 45 章三品类合成标题的字段口径（型号、键数、成色、轴体、
  箱说、RGB、包邮/自提），成色/轴体/键数参照 `docs/case-shiguang.md` §6.9；
  本文件就地生成，不跨章 import。
- 文档是“已分词”的空格分隔短文本，例如：

  ```text
  K87 87 键 机械 键盘 九成新 青轴 箱说全 RGB 背光 包邮 北京 朝阳 可小刀 实物 拍摄
  ```

- 型号 K87/K104/MECH-87/MECH-104、TWS-1/TWS-2 是教学虚构编号，与
  `docs/case-shiguang.md` §6.8 的 K0001–K0120 listing_id 无关，不对应真实品牌。

## 2. 规模与切分

- 默认 `make_corpus(n_docs=6000, seed=1010)`；每条文档约 14–17 个 token，
  总量约 9–10 万 token（按 `python main.py inspect` 的 `tokens` 回填）。
- `make_heldout_corpus` 用**不同语序/连接词**生成 held-out 文档。token 级 3-gram 用 `n_gram_overlap` 为 0（反馈读数，未验证）；字符级 3-gram 另有约 52%（max 57%）在 train 中出现（`scripts/check_ch10_overlap.py`），因为共享领域词和固定短语。因此这是「换模板的 held-out」，不是零重叠封闭集；表 10.7 的重叠列指 token 级。
- `build_bundle`：train = 正常文档 + 4 条 `META_TEXTS`；val/test 从 held-out
  语料按 50%/50% 切分（`split_seed=1011`），不使用正常模板做 val/test。
- 词表只用 train + `META_TEXTS` 构建（`min_freq=1`）；special tokens 固定为
  `<pad>=0`、`<unk>=1`、`<bos>=2`、`<eos>=3`。`heldout`/`的`/`在`/`交易`
  等连接词通过 `META_TEXTS` 进入词表，held-out 句子不会因为这些词全变 `<unk>`。
- 验证/测试仍可能含 train 未见的槽位组合，编码为 `<unk>`；这是固定词表的
  边界，不是数据错误。

## 3. 三个实验的数据口径

### scaling

- 固定 `seed=1010`、`HELDOUT_SEED=1410`、`split_seed=1011`；固定语料、词表、
  步数、batch/seq、优化器与学习率调度；只改 `d_model`（32/48/64/96）与层数。
- 训练窗口从 train 长序列随机采；验证窗口用固定 seed，保证不同模型拿到
  同一批 held-out val 窗口。
- 记录参数量、训练 token 数、val loss、val ppl、耗时（`elapsed_s`）；
  不把不同 tokenizer/数据集的 loss 放在一起比。

### mixture

- 固定词表（`MIXTURE_VOCAB_SEED=1310` 的三领域等权 train）、held-out 验证集
  （`HELDOUT_SEED=1410`）与模型初始化 seed（`MIXTURE_INIT_SEED=1910`）；
  只改键盘/耳机的采样权重（90:10、50:50、10:90）。
- 所有配比共用 `MIXTURE_DATA_SEED=1510`；领域池相同，全部加权文档参与训练，
  只有采样权重不同，避免“换配比同时换数据/初始化”的混淆。
- 默认读数（250 步、单 seed）没有出现预期交叉：键盘 4.514/4.468/4.549，
  耳机 4.614/4.652/4.666；正文表 10.5 与图 10.3 按反馈读数写（未验证）。
- 不粘锅权重为 0，只保证词表覆盖；本章不比较三个领域的绝对 loss。
- 真实配比的温度采样、课程学习、CPT 留给 C 第 9 章；本章 `rng.choices`
  是线性权重玩具。

### contamination

- 固定 `CONTAMINATION_DATA_SEED=1710`、`HELDOUT_SEED=1410`、`split_seed=1011`；
  clean/leak 共用 `CONTAMINATION_INIT_SEED=1810`，只改“是否注入 80 条 val 文档”。
- clean：正常 train + `META_TEXTS`；leak：同一份数据再拼前 80 条 held-out val。
- clean 的 token 级 3-gram 重叠为 0（反馈读数）；leak 的
  `val_token_3gram_overlap` 由 `contaminate` 输出（反馈读数 0.9209）。字符级 3-gram
  仍约 52%，因为共享领域词/固定短语；表 10.7 的重叠列指 token 级。
- val 与 test 使用同一 held-out 模板/分布；leak 后两者都降约 0.219，test 不是
  独立泛化证据。L2 只读正文表 10.7 的注入清单（clean 0 条、leak 80 条），
  不跑命令；L3 才跑 `contaminate` 并回填 loss/重叠列。

## 4. 与第 9/11 章的关系

- 第 45 章：BPE、token 计数、embedding、HF 模型卡；本章不重讲 tokenizer，
  用固定空格切分把注意力放在目标/规模/配比/污染。
- 第 47 章 P2：会用更适合小语料的 tokenizer、语料清洗/去重/许可、采样、
  基础评测、数据卡/模型卡；本章 TinyLM 不是 P2 代码。
- 本章不做中文分词、句向量、检索、SFT、对齐、推理优化。

## 5. 本章不做什么

- 不写正式数据卡/模型卡；不登记平台数据；不声称任何平台事实。
- 不下载/分发第三方语料或模型权重；不包含真实用户文本、订单号、个人信息。
- 不把合成语料的 loss/ppl 当业务效果；不把 scaling 示意当论文复现。
- 不跑网络、不需要 API key；所有命令 CPU 可跑。

## 6. 隐私与许可

- 语料由代码生成，随仓库代码一起使用；无第三方数据/图片/文本。
- 型号与地名只作教学模板；不对应真实卖家/买家/商品。
- 论文只引用标题/作者/年份/链接，不复制大段原文；论文结论在正文按“经验规律”
  表述，不写成本书实验的结论。
