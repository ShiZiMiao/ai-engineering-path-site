from tokenizer import (
    SPECIAL_TOKENS,
    decode_ids,
    encode_record,
    load_tokenizer,
    special_ids,
    to_example,
    train_tokenizer,
)

TEXTS = [
    "品类：数码｜成色：九成新｜卖点：青轴、箱说全｜标题：K87 机械键盘 九成新｜描述：K87 机械键盘，青轴，箱说全。",
    "品类：图书｜成色：八成新｜卖点：无笔记、正版｜标题：高等数学教材 八成新｜描述：高等数学教材，无笔记，正版。",
    "品类：生活用品｜成色：全新｜卖点：全新未拆、包邮｜标题：不粘锅 全新未拆｜描述：不粘锅，全新未拆，包邮。",
    "品类：家具｜成色：九成新｜卖点：自提、可拆装｜标题：书桌 九成新｜描述：书桌，九成新，可拆装，自提。",
] * 8


def _tokenizer(tmp_path):
    return train_tokenizer(TEXTS, vocab_size=512, min_frequency=1, save_path=tmp_path / "tok.json")


def test_roundtrip_and_specials(tmp_path):
    tokenizer = _tokenizer(tmp_path)
    ids = tokenizer.encode(TEXTS[0], add_special_tokens=False).ids
    assert decode_ids(tokenizer, ids) == TEXTS[0]
    assert set(special_ids(tokenizer)) == set(SPECIAL_TOKENS)
    loaded = load_tokenizer(tmp_path / "tok.json")
    assert loaded.encode(TEXTS[0], add_special_tokens=False).ids == ids


def test_fixed_length_and_shift(tmp_path):
    tokenizer = _tokenizer(tmp_path)
    # 短文本：补齐，最后是 <pad>
    ids = encode_record(tokenizer, "键盘", max_len=32)
    assert len(ids) == 32
    assert ids[0] == special_ids(tokenizer)["<bos>"]
    assert ids[-1] == special_ids(tokenizer)["<pad>"]
    inputs, targets = to_example(ids)
    assert len(inputs) == 31 and len(targets) == 31
    assert inputs[1:] == targets[:-1]

    # 长文本：截断，最后是 <eos>，不是 <pad>
    truncated = encode_record(tokenizer, TEXTS[1] * 5, max_len=32)
    assert len(truncated) == 32
    assert truncated[0] == special_ids(tokenizer)["<bos>"]
    assert truncated[-1] == special_ids(tokenizer)["<eos>"]
