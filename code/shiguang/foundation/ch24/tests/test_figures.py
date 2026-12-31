from __future__ import annotations

from make_figures import generate_all


def test_generate_all_png(tmp_path) -> None:
    paths = generate_all(tmp_path)
    assert len(paths) == 8
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 0


def test_generate_book_svg_assets(tmp_path) -> None:
    paths = generate_all(tmp_path, tmp_path / "book")
    assert len(paths) == 16
    names = {path.name for path in paths}
    for stem in (
        "fig-24-1-binomial-pmf",
        "fig-24-2-bayes-tree",
        "fig-24-3-sampling",
        "fig-24-4-entropy",
    ):
        assert f"{stem}-light.svg" in names
        assert f"{stem}-dark.svg" in names
