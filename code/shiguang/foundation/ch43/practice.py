"""第 7 章练习 TODO：形状账本、encode/pad、参数量、手写 cell、mask、NER、ROUGE 与任务地图。

`tests/test_practice.py` 默认跳过这些测试；做完一个 TODO，删掉对应
skip，再跑 `pytest`。L3 的 TODO 8–9 不计入统一验收。
"""

from __future__ import annotations


def shape_ledger() -> dict[str, tuple[int, ...]]:
    """TODO 1：返回一个 batch 的 ids、mask、embedding、hidden、logits 形状。"""
    raise NotImplementedError("TODO 1：用 inspect 的读数填形状账本")


def encode_pad_batch() -> tuple[list[list[int]], list[int], list[list[bool]]]:
    """TODO 1b：用 CharVocab.build(["键盘", "退款"]) 编码两条文本并 pad。

    编码 "键盘" 与 "退款键盘"；返回 (ids, lengths, mask) 的 list 形式。
    ids 形状 2×4，lengths 为 [2, 4]，mask 第二行前两个为 True。
    """
    raise NotImplementedError("TODO 1b：写 encode + pad_batch，返回 list 形式")


def rnn_vs_lstm() -> tuple[int, int]:
    """TODO 2：返回 (RNN 参数量, LSTM 参数量)。"""
    raise NotImplementedError("TODO 2：跑 train --model rnn/lstm 并记录参数量")


def manual_cell_matches() -> bool:
    """TODO 3：手写 cell 与 nn.RNNCell 在同一组权重下是否一致。"""
    raise NotImplementedError("TODO 3：对照 manual_rnn_cell 与 nn.RNNCell")


def masked_mean_contrast(h_all, mask):
    """TODO 4：实现/复用与 masked_mean 等价的函数，并对照 no-mask 的差异。

    masked_mean 本身是对的；这里验证 mask 只对真实位置求平均。
    """
    raise NotImplementedError("TODO 4：实现 masked_mean 并说明 no-mask 分支的差异")


def span_f1_example() -> dict[str, float | int]:
    """TODO 5：给一个 gold/pred span 例子，返回 span-level micro P/R/F1。"""
    raise NotImplementedError("TODO 5：手算一个实体的 TP/FP/FN")


def rouge_l_example() -> dict[str, float]:
    """TODO 6：给一个候选摘要与参考句，返回字符级 ROUGE-L。"""
    raise NotImplementedError("TODO 6：手算 LCS 并对照 rouge_l")


def task_map() -> dict[str, str]:
    """TODO 7：返回分类/NER/摘要的“输出 + 损失 + 指标”一句话。"""
    raise NotImplementedError("TODO 7：按表 7.4 填写")


def manual_bptt_gradients():
    """TODO 8（L3）：不用 autograd 实现单层 RNN 的 BPTT，并与 autograd 对照。"""
    raise NotImplementedError("TODO 8（L3，可选）：手写 BPTT")


def summary_critique() -> list[str]:
    """TODO 9（L3）：写两条 ROUGE 高但摘要不好的理由，以及一条改进建议。"""
    raise NotImplementedError("TODO 9（L3，可选）：摘要评测批判")
