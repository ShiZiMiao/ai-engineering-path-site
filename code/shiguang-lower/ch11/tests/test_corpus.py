from corpus import (
    Record,
    build_corpus,
    clean_record,
    exact_dedup,
    jaccard,
    near_dedup,
    normalize_ws,
    parse_fields,
    shingles,
    strip_html,
)


def test_small_build_has_expected_stages():
    bundle = build_corpus(raw_docs=200)
    stats = bundle["stats"]
    assert stats["raw"] == 200
    assert stats["license_dropped"] > 0
    assert stats["clean_dropped"] > 0
    assert stats["exact_dropped"] > 0
    assert stats["near_dropped"] > 0
    assert stats["final"] == len(bundle["train"]) + len(bundle["val"]) + len(bundle["test"])
    assert stats["exact_overlap"] == 0
    assert len(bundle["train"]) + len(bundle["val"]) + len(bundle["test"]) == stats["final"]


def test_full_design_counts():
    bundle = build_corpus(raw_docs=12000)
    stats = bundle["stats"]
    assert stats["raw"] == 12000
    assert stats["license_dropped"] == 1200
    assert stats["clean_dropped"] == 600
    assert stats["exact_dropped"] == 600
    assert stats["near_dropped"] == 1200
    assert stats["final"] == 8400
    assert (stats["train"], stats["val"], stats["test"]) == (6720, 840, 840)
    assert stats["exact_overlap"] == 0
    assert "ngram_overlap_train_val" in stats


def test_near_threshold_changes_retention():
    low = build_corpus(raw_docs=200, near_dup_threshold=0.9)["stats"]
    high = build_corpus(raw_docs=200, near_dup_threshold=0.99)["stats"]
    assert high["near_dropped"] < low["near_dropped"]


def test_leaky_split_is_diagnostic_only():
    clean = build_corpus(raw_docs=200)
    leaky = build_corpus(raw_docs=200, leaky=True)
    assert clean["stats"]["leaky"] is False
    assert leaky["stats"]["leaky"] is True
    assert leaky["stats"]["final"] == len(leaky["train"]) + len(leaky["val"]) + len(leaky["test"])


def test_clean_text_and_alias():
    text = "<p>品类：3C ｜成色：九成新｜卖点：青轴、箱说全｜标题：K87 机械键盘 九成新｜描述：K87 机械键盘，九成新，箱说全，包邮。</p>"
    record = Record(
        "P1",
        "campus_notes",
        "synthetic-a",
        "数码",
        "九成新",
        "青轴、箱说全",
        "K87 机械键盘 九成新",
        "K87 机械键盘，九成新，箱说全，包邮。",
        text,
    )
    cleaned = clean_record(record)
    assert cleaned is not None
    assert "品类：数码" in cleaned.raw_text
    assert "<p>" not in cleaned.raw_text
    assert "3C" not in cleaned.raw_text


def test_parse_and_normalize():
    assert (
        parse_fields("品类：数码｜成色：九成新｜卖点：青轴｜标题：K87｜描述：九成新键盘")
        is not None
    )
    assert parse_fields("包邮") is None
    assert normalize_ws("  a  ｜  b  ") == "a｜b"
    assert strip_html("<p>hi</p>") == "hi"


def test_exact_and_near_dedup():
    a = Record(
        "P1",
        "s",
        "l",
        "数码",
        "九成新",
        "青轴",
        "K87 键盘",
        "K87 键盘 九成新 青轴 包邮",
        "品类：数码｜成色：九成新｜卖点：青轴｜标题：K87 键盘｜描述：K87 键盘 九成新 青轴 包邮",
    )
    b = Record(
        "P2",
        "s",
        "l",
        "数码",
        "九成新",
        "青轴",
        "K87 键盘",
        "K87 键盘 九成新 青轴 包邮",
        a.raw_text,
    )
    kept, dropped = exact_dedup([a, b])
    assert dropped == 1 and len(kept) == 1
    c = Record(
        "P3",
        "s",
        "l",
        "数码",
        "九成新",
        "青轴",
        "K87 键盘",
        "K87 键盘 九成新 青轴 包邮。",
        a.raw_text + "。",
        near_of="P1",
    )
    assert jaccard(shingles(a.raw_text), shingles(c.raw_text)) >= 0.8
    kept2, dropped2 = near_dedup([a, c], threshold=0.8)
    assert dropped2 == 1 and len(kept2) == 1
