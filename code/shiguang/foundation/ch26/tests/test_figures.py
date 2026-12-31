from __future__ import annotations

import warnings
from pathlib import Path

from make_figures import generate_all


def test_generate_all(tmp_path: Path) -> None:
    exports = tmp_path / "exports"
    book = tmp_path / "book"
    paths = generate_all(exports, book)
    assert len(paths) == 18
    assert len(list(exports.glob("*.png"))) == 10
    assert len(list(book.glob("*.svg"))) == 8
    for path in paths:
        assert path.is_file()
        assert path.stat().st_size > 0


def test_no_missing_glyphs(tmp_path: Path) -> None:
    exports = tmp_path / "exports"
    book = tmp_path / "book"
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        generate_all(exports, book)
    messages = [str(item.message) for item in caught]
    missing = [
        message for message in messages if "Glyph 7522" in message or "Glyph 8711" in message
    ]
    assert not missing
    svg_text = "\n".join(path.read_text(encoding="utf-8") for path in book.glob("*.svg"))
    assert "ᵢ" not in svg_text
    assert "∇" not in svg_text
