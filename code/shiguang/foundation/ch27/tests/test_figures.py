from __future__ import annotations

import matplotlib.pyplot as plt
import pytest
from make_figures import plot_overfitting, write_book_figures


def test_plot_overfitting() -> None:
    figure = plot_overfitting("light")
    assert len(figure.axes) == 2
    plt.close(figure)


def test_write_book_figures(tmp_path) -> None:
    paths = write_book_figures(tmp_path, None)
    assert len(paths) == 2
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 0


def test_unknown_theme() -> None:
    with pytest.raises(KeyError):
        plot_overfitting("sepia")
