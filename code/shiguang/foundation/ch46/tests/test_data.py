from __future__ import annotations

from data import (
    BOS_ID,
    EOS_ID,
    META_TEXTS,
    PAD_ID,
    SPLIT_SEED,
    UNK_ID,
    build_vocab,
    make_corpus,
    make_heldout_corpus,
    make_leaky_train,
    n_gram_overlap,
    split_documents,
    texts,
)


def test_corpus_has_three_domains_and_documents() -> None:
    documents = make_corpus(n_docs=60, seed=1010)
    assert len(documents) == 60
    assert {domain for domain, _ in documents} == {"keyboard", "earbud", "cookware"}
    assert all(text.split() for _, text in documents)


def test_split_has_no_overlap_and_covers_all() -> None:
    documents = [("keyboard", f"doc {index} 键盘") for index in range(100)]
    train, val, test = split_documents(documents, seed=1011)
    assert len(train) + len(val) + len(test) == len(documents)
    train_set = {text for _, text in train}
    val_set = {text for _, text in val}
    test_set = {text for _, text in test}
    assert train_set.isdisjoint(val_set)
    assert train_set.isdisjoint(test_set)
    assert val_set.isdisjoint(test_set)


def test_train_and_heldout_have_no_content_overlap() -> None:
    train = make_corpus(n_docs=600, seed=1010)
    meta = [("meta", text) for text in META_TEXTS]
    heldout = make_heldout_corpus(n_docs=180, seed=1410)
    _, val, test = split_documents(heldout, val_ratio=0.5, test_ratio=0.5, seed=SPLIT_SEED)
    train_texts = texts(train + meta)
    assert n_gram_overlap(train_texts, texts(val), 3) == 0.0
    assert n_gram_overlap(train_texts, texts(test), 5) == 0.0
    assert len({text for _, text in train}) == len(train)
    assert len({text for _, text in val}) == len(val)


def test_vocab_specials_and_unknown() -> None:
    documents = make_corpus(n_docs=40, seed=1010)
    vocab = build_vocab(documents)
    assert vocab.itos[PAD_ID] == "<pad>"
    assert vocab.itos[UNK_ID] == "<unk>"
    assert vocab.itos[BOS_ID] == "<bos>"
    assert vocab.itos[EOS_ID] == "<eos>"
    ids = vocab.encode("绝对不存在的词")
    assert ids[1] == UNK_ID
    assert ids[-1] == EOS_ID


def test_leaky_train_adds_validation_documents() -> None:
    documents = make_corpus(n_docs=80, seed=1010)
    train, val, _ = split_documents(documents, seed=1011)
    leaky = make_leaky_train(train, val, n=5)
    assert len(leaky) == len(train) + 5
    assert leaky[-5:] == val[:5]


def test_n_gram_overlap_detects_identical_texts() -> None:
    texts = ["K87 87 键 机械 键盘"]
    assert n_gram_overlap(texts, texts, n=3) == 1.0
    assert n_gram_overlap(["a b c"], ["x y z"], n=3) == 0.0
