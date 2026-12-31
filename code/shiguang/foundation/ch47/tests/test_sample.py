from model import GPT, GPTConfig
from sample import generate
from tokenizer import train_tokenizer, vocab_size

TEXTS = [
    "品类：数码｜成色：九成新｜卖点：青轴、箱说全｜标题：K87 机械键盘｜描述：K87 机械键盘，青轴，箱说全。",
    "品类：图书｜成色：八成新｜卖点：无笔记、正版｜标题：高等数学教材｜描述：高等数学教材，无笔记，正版。",
] * 8


def _model_and_tokenizer(tmp_path):
    tokenizer = train_tokenizer(
        TEXTS, vocab_size=512, min_frequency=1, save_path=tmp_path / "tok.json"
    )
    model = GPT(
        GPTConfig(
            vocab_size=vocab_size(tokenizer),
            d_model=32,
            n_heads=4,
            n_layers=1,
            d_ff=64,
            max_len=32,
            dropout=0.0,
        )
    )
    return model, tokenizer


def test_greedy_is_deterministic(tmp_path):
    model, tokenizer = _model_and_tokenizer(tmp_path)
    kwargs = dict(max_new_tokens=8, temperature=0.0, top_k=0, seed=1)
    first = generate(model, tokenizer, "品类：数码｜成色：九成新｜标题：", **kwargs)
    second = generate(model, tokenizer, "品类：数码｜成色：九成新｜标题：", **kwargs)
    assert first == second


def test_temperature_is_reproducible_with_seed(tmp_path):
    model, tokenizer = _model_and_tokenizer(tmp_path)
    kwargs = dict(max_new_tokens=8, temperature=1.0, top_k=20, seed=3)
    first = generate(model, tokenizer, "品类：数码｜", **kwargs)
    second = generate(model, tokenizer, "品类：数码｜", **kwargs)
    assert first == second
