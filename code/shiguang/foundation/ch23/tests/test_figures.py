from __future__ import annotations

from make_figures import generate_all


def test_generate_all_png(tmp_path) -> None:
    paths = generate_all(tmp_path)
    assert len(paths) == 6
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 0


def test_generate_book_svg_assets(tmp_path) -> None:
    paths = generate_all(tmp_path, tmp_path / "book")
    assert len(paths) == 12
    names = {path.name for path in paths}
    assert "fig-23-3-similarity-heatmap.svg" in names
    assert "fig-23-3-similarity-heatmap-dark.svg" in names
    assert "fig-23-4-energy.svg" in names
    assert "fig-23-4-energy-dark.svg" in names
    assert "fig-23-5-projection.svg" in names
    assert "fig-23-5-projection-dark.svg" in names
