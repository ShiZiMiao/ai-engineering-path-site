from __future__ import annotations

from make_figures import generate_all


def test_generate_all_png(tmp_path) -> None:
    paths = generate_all(tmp_path)
    assert len(paths) == 10
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 0


def test_generate_book_svg_assets(tmp_path) -> None:
    paths = generate_all(tmp_path, tmp_path / "book")
    assert len(paths) == 20
    names = {path.name for path in paths}
    for stem in (
        "fig-25-1-sampling-se",
        "fig-25-2-ci-coverage",
        "fig-25-3-difference-ci",
        "fig-25-4-ab-decision",
        "fig-25-5-bootstrap",
    ):
        assert f"{stem}-light.svg" in names
        assert f"{stem}-dark.svg" in names
