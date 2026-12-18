"""生成第 9 章图 9.1–9.4 的 light/dark SVG。

用法：在本目录执行 `python make_figures.py`；输出写到
`book/assets/images/chl09/`。图 9.5 是正文 Mermaid，不在此脚本。

脚本只用标准库拼矩形、文字和箭头；提交的 SVG 是同一布局的版本。
"""

from __future__ import annotations

from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "book" / "assets" / "images" / "chl09"

LIGHT = {
    "bg": "#ffffff",
    "title": "#111827",
    "text": "#374151",
    "muted": "#6b7280",
    "line": "#94a3b8",
    "blue_fill": "#eef2ff",
    "blue_stroke": "#a5b4fc",
    "blue_text": "#3730a3",
    "green_fill": "#f0fdf4",
    "green_stroke": "#86efac",
    "green_text": "#166534",
    "amber_fill": "#fef3c7",
    "amber_stroke": "#fbbf24",
    "amber_text": "#92400e",
    "purple_fill": "#f5f3ff",
    "purple_stroke": "#c4b5fd",
    "purple_text": "#4c1d95",
}

DARK = {
    "bg": "#0f172a",
    "title": "#f8fafc",
    "text": "#e5e7eb",
    "muted": "#94a3b8",
    "line": "#94a3b8",
    "blue_fill": "#172554",
    "blue_stroke": "#3b82f6",
    "blue_text": "#bfdbfe",
    "green_fill": "#052e16",
    "green_stroke": "#4ade80",
    "green_text": "#bbf7d0",
    "amber_fill": "#451a03",
    "amber_stroke": "#f59e0b",
    "amber_text": "#fde68a",
    "purple_fill": "#1e1b4b",
    "purple_stroke": "#7c3aed",
    "purple_text": "#ddd6fe",
}


def _text(x: int, y: int, value: str, size: int, fill: str, anchor: str = "start") -> str:
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-family="system-ui, Segoe UI, sans-serif">'
        f"{escape(value)}</text>"
    )


def _rect(x: int, y: int, w: int, h: int, fill: str, stroke: str, rx: int = 10) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    )


def _arrow(x1: int, y1: int, x2: int, y2: int, color: str) -> str:
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        'stroke-width="2" marker-end="url(#arrow)"/>'
    )


def _defs(color: str) -> str:
    return (
        f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" '
        f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/></marker></defs>'
    )


def _wrap(body: str, width: int, height: int, palette: dict[str, str], title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">'
        f'<rect width="{width}" height="{height}" fill="{palette["bg"]}"/>'
        f"{_defs(palette['line'])}"
        f"{_text(24, 36, title, 18, palette['title'])}"
        f"{body}</svg>\n"
    )


def fig_three_tokenizations(p: dict[str, str]) -> str:
    body = []
    body.append(_text(24, 92, "字符", 15, p["muted"]))
    body.append(_text(24, 172, "词", 15, p["muted"]))
    body.append(_text(24, 252, "子词", 15, p["muted"]))

    chars = ["K", "8", "7", "机", "械", "键", "盘", "九", "成", "新"]
    for index, char in enumerate(chars):
        x = 100 + index * 58
        body.append(_rect(x, 66, 48, 40, p["blue_fill"], p["blue_stroke"], 8))
        body.append(_text(x + 24, 93, char, 17, p["blue_text"], "middle"))
    body.append(_text(700, 92, "词表小，序列长", 14, p["muted"]))

    words = ["K87", "机械键盘", "九成新"]
    widths = [90, 130, 110]
    x = 100
    for word, width in zip(words, widths, strict=True):
        body.append(_rect(x, 146, width, 40, p["green_fill"], p["green_stroke"], 8))
        body.append(_text(x + width // 2, 173, word, 16, p["green_text"], "middle"))
        x += width + 20
    body.append(_text(520, 172, "词表大，遇到新词变 <unk>", 14, p["muted"]))

    subwords = ["K87", "机械", "键盘", "九成新"]
    widths = [80, 90, 90, 110]
    x = 100
    for word, width in zip(subwords, widths, strict=True):
        body.append(_rect(x, 226, width, 40, p["purple_fill"], p["purple_stroke"], 8))
        body.append(_text(x + width // 2, 253, word, 16, p["purple_text"], "middle"))
        x += width + 18
    body.append(_text(560, 252, "词表与序列长度的折中", 14, p["muted"]))

    body.append(
        _text(
            24,
            322,
            "同一句标题，三种切法；本章用子词，把“机械”“键盘”这类高频片段保留下来。",
            14,
            p["text"],
        )
    )
    return _wrap("".join(body), 900, 350, p, "图 9.1 字符、词与子词三种切法（示意）")


def fig_bpe_loop(p: dict[str, str]) -> str:
    body = []
    steps = [
        ("语料", "按空格切词\n补 </w>"),
        ("统计相邻对", "按词频加权\n数 (a,b)"),
        ("合并最高频", "同频按字典序\n取最小"),
        ("更新词表", "加新 token\n重写语料"),
    ]
    for index, (title, detail) in enumerate(steps):
        x = 30 + index * 220
        body.append(_rect(x, 100, 180, 96, p["blue_fill"], p["blue_stroke"], 12))
        body.append(_text(x + 90, 132, title, 17, p["blue_text"], "middle"))
        for line_no, line in enumerate(detail.split("\n")):
            body.append(_text(x + 90, 158 + line_no * 20, line, 13, p["text"], "middle"))
        if index < 3:
            body.append(_arrow(x + 184, 148, x + 214, 148, p["line"]))
    body.append(
        '<path d="M 810 200 C 810 250, 340 250, 340 200" fill="none" '
        f'stroke="{p["line"]}" stroke-width="2" marker-end="url(#arrow)"/>'
    )
    body.append(
        _text(575, 248, "重复，直到词表满或没有频次 ≥ min_frequency 的对", 14, p["muted"], "middle")
    )
    body.append(
        _text(
            24,
            296,
            "BPE 学到的是一张“先合并谁、后合并谁”的顺序表；encode 必须按同一顺序应用。",
            14,
            p["text"],
        )
    )
    return _wrap("".join(body), 900, 320, p, "图 9.2 BPE 的合并循环（示意）")


def fig_embedding_static_context(p: dict[str, str]) -> str:
    body = []
    body.append(_text(24, 70, "静态：查表", 16, p["title"]))
    body.append(_rect(30, 96, 90, 44, p["blue_fill"], p["blue_stroke"], 8))
    body.append(_text(75, 123, "id=2", 16, p["blue_text"], "middle"))
    body.append(_arrow(124, 118, 176, 118, p["line"]))
    body.append(_rect(180, 86, 190, 64, p["green_fill"], p["green_stroke"], 10))
    body.append(_text(275, 112, "Embedding 矩阵", 14, p["green_text"], "middle"))
    body.append(_text(275, 134, "V 行 × D 列", 13, p["text"], "middle"))
    body.append(_arrow(374, 118, 426, 118, p["line"]))
    body.append(_rect(430, 96, 120, 44, p["purple_fill"], p["purple_stroke"], 8))
    body.append(_text(490, 123, "向量 v₂", 15, p["purple_text"], "middle"))
    body.append(_text(30, 190, "同一个 id 永远取同一行；随机初始化时没有语义。", 13, p["muted"]))

    body.append(_text(24, 238, "上下文：编码器算出来", 16, p["title"]))
    body.append(_rect(30, 264, 150, 70, p["amber_fill"], p["amber_stroke"], 10))
    body.append(_text(105, 292, "句子 A", 14, p["amber_text"], "middle"))
    body.append(_text(105, 314, "键盘按键失灵", 13, p["text"], "middle"))
    body.append(_rect(30, 344, 150, 40, p["amber_fill"], p["amber_stroke"], 10))
    body.append(_text(105, 370, "句子 B：他键盘弹得好", 12, p["text"], "middle"))
    body.append(_arrow(184, 310, 236, 310, p["line"]))
    body.append(_rect(240, 280, 160, 90, p["green_fill"], p["green_stroke"], 10))
    body.append(_text(320, 312, "Transformer", 15, p["green_text"], "middle"))
    body.append(_text(320, 336, "按整句算", 13, p["text"], "middle"))
    body.append(_arrow(404, 310, 456, 310, p["line"]))
    body.append(_rect(460, 274, 150, 40, p["purple_fill"], p["purple_stroke"], 8))
    body.append(_text(535, 300, "键盘｜句 A", 13, p["purple_text"], "middle"))
    body.append(_rect(460, 330, 150, 40, p["blue_fill"], p["blue_stroke"], 8))
    body.append(_text(535, 356, "键盘｜句 B", 13, p["blue_text"], "middle"))
    body.append(_text(630, 300, "两个向量不同", 14, p["muted"]))
    body.append(_text(630, 322, "≠ 查表", 14, p["muted"]))
    body.append(
        _text(24, 408, "余弦只说明“这组向量有多接近”，不直接等于词义相同。", 13, p["muted"])
    )
    return _wrap("".join(body), 900, 430, p, "图 9.3 静态查表与上下文表示（示意）")


def fig_hf_assets(p: dict[str, str]) -> str:
    body = []
    body.append(_rect(40, 60, 720, 130, p["blue_fill"], p["blue_stroke"], 12))
    body.append(_text(60, 88, "HuggingFace 模型仓库", 16, p["blue_text"]))
    files = [
        "config.json",
        "tokenizer 文件",
        "model.safetensors",
        "README（模型卡）",
        "LICENSE",
    ]
    for index, name in enumerate(files):
        x = 60 + index * 138
        body.append(_rect(x, 108, 124, 54, p["bg"], p["blue_stroke"], 8))
        body.append(_text(x + 62, 140, name, 11, p["text"], "middle"))

    body.append(_arrow(230, 194, 230, 234, p["line"]))
    body.append(_arrow(400, 194, 400, 234, p["line"]))
    body.append(_arrow(570, 194, 570, 234, p["line"]))
    tools = [
        ("AutoTokenizer", "文本 → id"),
        ("AutoModel", "id → hidden states"),
        ("pipeline", "几步跑通"),
    ]
    for index, (name, detail) in enumerate(tools):
        x = 130 + index * 190
        body.append(_rect(x, 238, 170, 68, p["green_fill"], p["green_stroke"], 10))
        body.append(_text(x + 85, 266, name, 15, p["green_text"], "middle"))
        body.append(_text(x + 85, 290, detail, 12, p["text"], "middle"))

    body.append(_arrow(400, 310, 400, 350, p["line"]))
    body.append(_rect(190, 354, 420, 64, p["amber_fill"], p["amber_stroke"], 10))
    body.append(
        _text(
            400,
            382,
            "你的代码：from_pretrained(..., revision=<commit>)",
            15,
            p["amber_text"],
            "middle",
        )
    )
    body.append(_text(400, 404, "先读模型卡与 LICENSE，再决定能不能用", 12, p["text"], "middle"))
    body.append(
        _text(
            24,
            462,
            "权重只是资产的一部分；tokenizer、config、模型卡与许可证共同决定它能不能用。",
            13,
            p["muted"],
        )
    )
    return _wrap("".join(body), 800, 490, p, "图 9.4 HuggingFace 模型仓库的资产与读取入口（示意）")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig-09-1-three-tokenizations": fig_three_tokenizations,
        "fig-09-2-bpe-loop": fig_bpe_loop,
        "fig-09-3-embedding-static-context": fig_embedding_static_context,
        "fig-09-4-hf-assets": fig_hf_assets,
    }
    for name, builder in figures.items():
        for suffix, palette in (("light", LIGHT), ("dark", DARK)):
            path = OUT / f"{name}-{suffix}.svg"
            path.write_text(builder(palette), encoding="utf-8")
            print(f"wrote {path}")


if __name__ == "__main__":
    main()
