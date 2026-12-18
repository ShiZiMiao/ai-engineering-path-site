"""生成第 8 章图 8.1–8.4 的 light/dark SVG。

用法：在本目录执行 `python make_figures.py`。输出写到
`book/assets/images/chl08/`。图 8.5 是正文 Mermaid，不在此脚本。

脚本用最小矩形/文字/箭头拼图；提交的 SVG 是同一布局的版本。重跑会覆盖
同名文件，改图时先改脚本或直接改 SVG，保持两者一致。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "book" / "assets" / "images" / "chl08"

LIGHT = {
    "bg": "#ffffff",
    "title": "#111827",
    "text": "#374151",
    "muted": "#6b7280",
    "arrow": "#64748b",
    "blue_fill": "#eef2ff",
    "blue_stroke": "#a5b4fc",
    "blue_text": "#3730a3",
    "purple_fill": "#f5f3ff",
    "purple_stroke": "#c4b5fd",
    "purple_text": "#4c1d95",
    "cyan_fill": "#ecfeff",
    "cyan_stroke": "#67e8f9",
    "cyan_text": "#155e75",
    "amber_fill": "#fef3c7",
    "amber_stroke": "#fbbf24",
    "amber_text": "#92400e",
    "green_fill": "#f0fdf4",
    "green_stroke": "#86efac",
    "green_text": "#166534",
}

DARK = {
    "bg": "#0f172a",
    "title": "#f8fafc",
    "text": "#e5e7eb",
    "muted": "#94a3b8",
    "arrow": "#94a3b8",
    "blue_fill": "#172554",
    "blue_stroke": "#3b82f6",
    "blue_text": "#bfdbfe",
    "purple_fill": "#1e1b4b",
    "purple_stroke": "#7c3aed",
    "purple_text": "#ddd6fe",
    "cyan_fill": "#164e63",
    "cyan_stroke": "#22d3ee",
    "cyan_text": "#cffafe",
    "amber_fill": "#451a03",
    "amber_stroke": "#f59e0b",
    "amber_text": "#fde68a",
    "green_fill": "#052e16",
    "green_stroke": "#4ade80",
    "green_text": "#bbf7d0",
}


def _header(width: int, height: int, palette: dict[str, str], title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{title}">',
        f'  <rect width="{width}" height="{height}" fill="{palette["bg"]}"/>',
        f'  <text x="24" y="32" font-size="18" font-weight="700" '
        f'fill="{palette["title"]}">{title}</text>',
        '  <g font-family="sans-serif">',
    ]


def _footer(palette: dict[str, str], arrow_id: str) -> list[str]:
    return [
        "  </g>",
        "  <defs>",
        f'    <marker id="{arrow_id}" markerWidth="8" markerHeight="8" '
        'refX="6" refY="4" orient="auto">',
        f'      <path d="M0,0 L8,4 L0,8 Z" fill="{palette["arrow"]}"/>',
        "    </marker>",
        "  </defs>",
        "</svg>",
    ]


def _box(
    x: int,
    y: int,
    w: int,
    h: int,
    fill: str,
    stroke: str,
    lines: list[str],
    text_color: str,
    size: int = 13,
) -> list[str]:
    out = [
        f'    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" '
        f'fill="{fill}" stroke="{stroke}"/>'
    ]
    for index, line in enumerate(lines):
        out.append(
            f'    <text x="{x + 14}" y="{y + 24 + index * 20}" font-size="{size}" '
            f'fill="{text_color}">{line}</text>'
        )
    return out


def _line(x1: int, y1: int, x2: int, y2: int, color: str, arrow_id: str) -> str:
    return (
        f'    <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="2" marker-end="url(#{arrow_id})"/>'
    )


def fig1(palette: dict[str, str], suffix: str) -> str:
    p = palette
    aid = f"arrow-{suffix}"
    body = _header(960, 420, p, "RNN 串行回看 vs 自注意力全局回看（示意）")
    body += [
        f'    <text x="24" y="70" font-size="15" font-weight="700" '
        f'fill="{p["purple_text"]}">RNN/LSTM：一步步传笔记</text>',
        f'    <text x="500" y="70" font-size="15" font-weight="700" '
        f'fill="{p["cyan_text"]}">自注意力：每个位置直接看其他位置</text>',
    ]
    for index in range(4):
        x = 40 + index * 90
        body += _box(
            x,
            180,
            70,
            40,
            p["purple_fill"],
            p["purple_stroke"],
            [f"h{index + 1}"],
            p["purple_text"],
        )
        body += _box(
            x, 300, 70, 40, p["blue_fill"], p["blue_stroke"], [f"x{index + 1}"], p["blue_text"]
        )
        body.append(_line(x + 35, 300, x + 35, 224, p["arrow"], aid))
    for index in range(3):
        body.append(_line(110 + index * 90, 200, 126 + index * 90, 200, p["arrow"], aid))
    for index in range(4):
        x = 520 + index * 90
        body += _box(
            x, 160, 70, 40, p["cyan_fill"], p["cyan_stroke"], [f"y{index + 1}"], p["cyan_text"]
        )
        body += _box(
            x, 300, 70, 40, p["blue_fill"], p["blue_stroke"], [f"x{index + 1}"], p["blue_text"]
        )
    for source in range(4):
        for target in range(4):
            body.append(
                _line(
                    520 + source * 90 + 35,
                    300,
                    520 + target * 90 + 35,
                    204,
                    p["muted"],
                    aid,
                )
            )
    body += [
        f'    <text x="24" y="382" font-size="13" fill="{p["text"]}">'
        "h_t 依赖 h_{t-1}；任意两位置要走 O(T) 步，训练不能并行。</text>",
        f'    <text x="500" y="382" font-size="13" fill="{p["text"]}">'
        "任意两位置 1 步；可并行；代价是 T×T 注意力矩阵，成本 O(T²)。</text>",
    ]
    body += _footer(p, aid)
    return "\n".join(body) + "\n"


def fig2(palette: dict[str, str], suffix: str) -> str:
    p = palette
    aid = f"arrow-{suffix}"
    body = _header(960, 460, p, "自注意力：Q、K、V 的三步")
    body += _box(
        24, 150, 130, 70, p["blue_fill"], p["blue_stroke"], ["输入 X", "(B,T,D)"], p["blue_text"]
    )
    body += _box(
        190,
        70,
        150,
        210,
        p["purple_fill"],
        p["purple_stroke"],
        ["三组线性投影", "W_Q：X → Q", "W_K：X → K", "W_V：X → V"],
        p["purple_text"],
    )
    body += _box(
        380,
        70,
        170,
        210,
        p["cyan_fill"],
        p["cyan_stroke"],
        ["Q / K / V", "Q (B,T,d_k)", "K (B,T,d_k)", "V (B,T,d_v)"],
        p["cyan_text"],
    )
    body += _box(
        590,
        70,
        170,
        54,
        p["amber_fill"],
        p["amber_stroke"],
        ["scores = QKᵀ / √d_k"],
        p["amber_text"],
    )
    body += _box(
        590,
        140,
        170,
        54,
        p["amber_fill"],
        p["amber_stroke"],
        ["mask（True=可见）"],
        p["amber_text"],
    )
    body += _box(
        590, 210, 170, 54, p["green_fill"], p["green_stroke"], ["softmax(dim=-1)"], p["green_text"]
    )
    body += _box(
        590,
        310,
        170,
        70,
        p["green_fill"],
        p["green_stroke"],
        ["output = weights @ V", "(B,T,d_v)"],
        p["green_text"],
    )
    body += [
        _line(154, 185, 184, 150, p["arrow"], aid),
        _line(154, 185, 184, 185, p["arrow"], aid),
        _line(154, 185, 184, 220, p["arrow"], aid),
        _line(340, 150, 374, 150, p["arrow"], aid),
        _line(340, 185, 374, 185, p["arrow"], aid),
        _line(340, 220, 374, 220, p["arrow"], aid),
        _line(550, 97, 584, 97, p["arrow"], aid),
        _line(675, 124, 675, 136, p["arrow"], aid),
        _line(675, 194, 675, 206, p["arrow"], aid),
        _line(675, 264, 675, 304, p["arrow"], aid),
    ]
    body += [
        f'    <text x="24" y="420" font-size="13" fill="{p["text"]}">'
        "缩放把点积尺度拉回；mask 在 softmax 之前；正常行和为 1，全屏蔽行全 0。</text>",
    ]
    body += _footer(p, aid)
    return "\n".join(body) + "\n"


def fig3(palette: dict[str, str], suffix: str) -> str:
    p = palette
    aid = f"arrow-{suffix}"
    body = _header(960, 460, p, "多头注意力：拆开、并行、再拼回")
    body += _box(
        24,
        190,
        130,
        70,
        p["blue_fill"],
        p["blue_stroke"],
        ["输入 X", "(B,T,d_model)"],
        p["blue_text"],
    )
    for index, y in enumerate((60, 180, 300)):
        label = "h" if index == 2 else str(index + 1)
        body += _box(
            230,
            y,
            310,
            80,
            p["purple_fill"],
            p["purple_stroke"],
            [f"head {label}", f"Q{label},K{label},V{label} → attention → (B,T,d_head)"],
            p["purple_text"],
        )
    body += _box(
        600,
        180,
        140,
        100,
        p["cyan_fill"],
        p["cyan_stroke"],
        ["Concat", "(B,T,d_model)", "d_head=d_model/h"],
        p["cyan_text"],
    )
    body += _box(
        780,
        180,
        140,
        100,
        p["green_fill"],
        p["green_stroke"],
        ["W_O", "(B,T,d_model)"],
        p["green_text"],
    )
    body += [
        _line(154, 225, 224, 100, p["arrow"], aid),
        _line(154, 225, 224, 220, p["arrow"], aid),
        _line(154, 225, 224, 340, p["arrow"], aid),
        _line(540, 100, 594, 210, p["arrow"], aid),
        _line(540, 220, 594, 230, p["arrow"], aid),
        _line(540, 340, 594, 250, p["arrow"], aid),
        _line(740, 230, 774, 230, p["arrow"], aid),
        f'    <text x="24" y="420" font-size="13" fill="{p["text"]}">'
        "每个头在自己的 d_head 子空间里算注意力；头之间并行，最后拼接。</text>",
        f'    <text x="24" y="442" font-size="13" fill="{p["text"]}">'
        "Q/K/V/O 四组投影约 4·d_model² 参数；头数改变形状，不改变总量。</text>",
    ]
    body += _footer(p, aid)
    return "\n".join(body) + "\n"


def fig4(palette: dict[str, str], suffix: str) -> str:
    p = palette
    aid = f"arrow-{suffix}"
    body = _header(960, 640, p, "pre-LN Transformer 块：先归一化，再过子层，最后加残差")
    body += _box(
        300, 60, 260, 50, p["blue_fill"], p["blue_stroke"], ["输入 x (B,T,d_model)"], p["blue_text"]
    )
    body += _box(
        300,
        140,
        260,
        50,
        p["purple_fill"],
        p["purple_stroke"],
        ["LayerNorm / RMSNorm"],
        p["purple_text"],
    )
    body += _box(
        300,
        220,
        260,
        50,
        p["cyan_fill"],
        p["cyan_stroke"],
        ["多头自注意力（带 mask）"],
        p["cyan_text"],
    )
    body += _box(
        300,
        340,
        260,
        50,
        p["purple_fill"],
        p["purple_stroke"],
        ["LayerNorm / RMSNorm"],
        p["purple_text"],
    )
    body += _box(
        300,
        420,
        260,
        50,
        p["green_fill"],
        p["green_stroke"],
        ["前馈网络 FFN（逐位置）"],
        p["green_text"],
    )
    body += _box(
        300,
        550,
        260,
        50,
        p["blue_fill"],
        p["blue_stroke"],
        ["输出（接下一个块或任务头）"],
        p["blue_text"],
    )
    body += [
        f'    <circle cx="430" cy="300" r="16" fill="{p["amber_fill"]}" stroke="{p["amber_stroke"]}"/>',
        f'    <text x="424" y="306" font-size="16" font-weight="700" fill="{p["amber_text"]}">+</text>',
        f'    <circle cx="430" cy="500" r="16" fill="{p["amber_fill"]}" stroke="{p["amber_stroke"]}"/>',
        f'    <text x="424" y="506" font-size="16" font-weight="700" fill="{p["amber_text"]}">+</text>',
        _line(430, 110, 430, 136, p["arrow"], aid),
        _line(430, 190, 430, 216, p["arrow"], aid),
        _line(430, 270, 430, 284, p["arrow"], aid),
        _line(430, 316, 430, 336, p["arrow"], aid),
        _line(430, 390, 430, 416, p["arrow"], aid),
        _line(430, 470, 430, 484, p["arrow"], aid),
        _line(430, 516, 430, 546, p["arrow"], aid),
        f'    <polyline points="300,85 260,85 260,300 410,300" fill="none" '
        f'stroke="{p["amber_stroke"]}" stroke-width="2"/>',
        f'    <polyline points="446,300 640,300 640,500 450,500" fill="none" '
        f'stroke="{p["amber_stroke"]}" stroke-width="2"/>',
        f'    <text x="24" y="618" font-size="13" fill="{p["text"]}">'
        "h = x + MHA(LN(x))；out = h + FFN(LN(h))。残差给梯度恒等路径，LN 管住尺度。</text>",
    ]
    body += _footer(p, aid)
    return "\n".join(body) + "\n"


FIGURES = {
    "fig-08-1-serial-vs-global": fig1,
    "fig-08-2-qkv": fig2,
    "fig-08-3-multi-head": fig3,
    "fig-08-4-transformer-block": fig4,
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for stem, builder in FIGURES.items():
        for suffix, palette in (("light", LIGHT), ("dark", DARK)):
            path = OUT / f"{stem}-{suffix}.svg"
            path.write_text(builder(palette, suffix), encoding="utf-8")
            print(f"wrote {path}")


if __name__ == "__main__":
    main()
