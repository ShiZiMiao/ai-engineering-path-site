"""生成图 7.1–7.3 的 light/dark SVG；图 7.4 是正文 Mermaid，不在此脚本。

运行：python make_figures.py
输出：book/assets/images/chl07/fig-07-*-light/dark.svg
"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "book" / "assets" / "images" / "chl07"

THEMES = {
    "light": {
        "bg": "#ffffff",
        "title": "#111827",
        "text": "#374151",
        "muted": "#6b7280",
        "stroke": "#64748b",
        "boxes": [
            ("#f5f3ff", "#c4b5fd", "#4c1d95"),
            ("#eef2ff", "#a5b4fc", "#3730a3"),
            ("#ecfeff", "#67e8f9", "#155e75"),
            ("#fef3c7", "#fbbf24", "#92400e"),
            ("#f0fdf4", "#86efac", "#166534"),
        ],
    },
    "dark": {
        "bg": "#0f172a",
        "title": "#f8fafc",
        "text": "#e5e7eb",
        "muted": "#94a3b8",
        "stroke": "#94a3b8",
        "boxes": [
            ("#1e1b4b", "#7c3aed", "#ddd6fe"),
            ("#172554", "#3b82f6", "#bfdbfe"),
            ("#083344", "#22d3ee", "#a5f3fc"),
            ("#451a03", "#f59e0b", "#fde68a"),
            ("#052e16", "#4ade80", "#bbf7d0"),
        ],
    },
}


def _box(x: int, y: int, w: int, h: int, lines: list[str], theme: dict, index: int) -> str:
    fill, stroke, text = theme["boxes"][index % len(theme["boxes"])]
    body = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}"/>'
    ]
    for row, line in enumerate(lines):
        size = 15 if row == 0 else 12
        weight = ' font-weight="700"' if row == 0 else ""
        body.append(
            f'<text x="{x + 14}" y="{y + 24 + row * 20}" font-size="{size}"{weight} fill="{text}">{line}</text>'
        )
    return "\n".join(body)


def _svg(title: str, body: str, theme: dict) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 460" role="img" aria-label="{title}">
  <rect width="960" height="460" fill="{theme["bg"]}"/>
  <text x="24" y="32" font-size="18" font-weight="700" fill="{theme["title"]}">{title}</text>
  <g font-family="sans-serif">
{body}
  </g>
</svg>
'''


def figure_one(theme: dict) -> str:
    boxes = [
        (24, "工单文本", ["订单 SP0001 的机械键盘", "昨天到货，按键失灵，", "想申请退款。"]),
        (224, "字符 token", ["订 单 [空格] S P", "0 0 0 1 ...", "长度约 35"]),
        (424, "id 序列", ["13 7 21 8 ...", "id 没有语义", "0=<pad>, 1=<unk>"]),
        (624, "padding/mask", ["补 0 到 batch 最大长", "mask=1 真实位置", "mask=0 填充位置"]),
        (804, "批次张量", ["ids (B,T)", "mask (B,T)", "lengths (B,)"]),
    ]
    parts = [_box(x, 70, 150, 110, lines, theme, i) for i, (x, _, lines) in enumerate(boxes)]
    for x in (174, 374, 574, 774):
        parts.append(
            f'<line x1="{x}" y1="125" x2="{x + 44}" y2="125" stroke="{theme["stroke"]}" '
            f'stroke-width="2" marker-end="url(#arrow)"/>'
        )
    parts.append(
        f'<text x="24" y="230" font-size="13" fill="{theme["text"]}">T 随 batch 内最长工单变化；短工单补到同样长。</text>'
    )
    parts.append(
        f'<text x="24" y="256" font-size="13" fill="{theme["text"]}">embedding 再把 id 查成 (B,T,D)；mask 不是 Attention mask。</text>'
    )
    parts.append(
        f'<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="4" '
        f'orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="{theme["stroke"]}"/></marker></defs>'
    )
    return _svg("文本 → 字符 token → id → padding/mask → (B,T)", "\n".join(parts), theme)


def figure_two(theme: dict) -> str:
    parts: list[str] = []
    parts.append(_box(330, 60, 260, 48, ["h0 = 0（初始状态）"], theme, 0))
    rows = [
        (150, "x1", "h1 = tanh(x1Wx + h0Wh + b)"),
        (240, "x2", "h2 = tanh(x2Wx + h1Wh + b)"),
        (380, "xT", "hT = tanh(xTWx + hT-1Wh + b)"),
    ]
    for y, x_label, h_label in rows:
        parts.append(_box(90, y, 120, 48, [x_label], theme, 1))
        parts.append(_box(330, y, 300, 48, [h_label], theme, 0))
        parts.append(
            f'<line x1="210" y1="{y + 24}" x2="326" y2="{y + 24}" stroke="{theme["stroke"]}" '
            f'stroke-width="2" marker-end="url(#arrow)"/>'
        )
    for y1, y2 in ((108, 146), (198, 236), (288, 376)):
        parts.append(
            f'<line x1="450" y1="{y1}" x2="450" y2="{y2}" stroke="{theme["stroke"]}" '
            f'stroke-width="2" marker-end="url(#arrow)"/>'
        )
    parts.append(
        f'<text x="24" y="448" font-size="13" fill="{theme["muted"]}">'
        "h0 是初始状态；第一步读 x1 得到 h1，没有 x0 参与更新。</text>"
    )
    parts.append(
        f'<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="4" '
        f'orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="{theme["stroke"]}"/></marker></defs>'
    )
    return _svg("RNN 时间展开：h0 是初始状态，x1 到 xT 依次更新", "\n".join(parts), theme)


def figure_three(theme: dict) -> str:
    parts = [
        _box(40, 90, 150, 52, ["c(t-1)"], theme, 0),
        _box(760, 90, 150, 52, ["c(t)"], theme, 0),
        f'<line x1="190" y1="116" x2="756" y2="116" stroke="{theme["stroke"]}" stroke-width="3"/>',
        f'<text x="380" y="106" font-size="12" fill="{theme["text"]}">cell state：长期记忆的传送带</text>',
        _box(220, 190, 150, 62, ["遗忘门", "σ → 保留多少旧 c"], theme, 3),
        _box(400, 190, 150, 62, ["输入门", "σ × tanh → 写多少新 c"], theme, 4),
        _box(580, 190, 150, 62, ["输出门", "σ → 输出多少 h_t"], theme, 1),
        _box(100, 320, 150, 52, ["h(t-1)"], theme, 1),
        _box(290, 320, 150, 52, ["x_t"], theme, 1),
        _box(760, 320, 150, 52, ["h(t)"], theme, 4),
        f'<line x1="295" y1="252" x2="295" y2="120" stroke="{theme["stroke"]}" stroke-width="2" marker-end="url(#arrow)"/>',
        f'<line x1="475" y1="252" x2="475" y2="120" stroke="{theme["stroke"]}" stroke-width="2" marker-end="url(#arrow)"/>',
        f'<line x1="655" y1="252" x2="700" y2="310" stroke="{theme["stroke"]}" stroke-width="2" marker-end="url(#arrow)"/>',
        f'<line x1="250" y1="346" x2="286" y2="346" stroke="{theme["stroke"]}" stroke-width="2" marker-end="url(#arrow)"/>',
        f'<line x1="440" y1="346" x2="756" y2="346" stroke="{theme["stroke"]}" stroke-width="2" marker-end="url(#arrow)"/>',
        f'<text x="24" y="420" font-size="12" fill="{theme["muted"]}">示意：门控的具体矩阵与偏置不在图上；h(t-1)/x_t 到三个门的输入连线从略；“忘、写、出”三件事要能说清。</text>',
        f'<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="4" '
        f'orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="{theme["stroke"]}"/></marker></defs>',
    ]
    return _svg("LSTM：cell state 与三个门", "\n".join(parts), theme)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    builders = {
        "fig-07-1-text-to-tensor": figure_one,
        "fig-07-2-rnn-unroll": figure_two,
        "fig-07-3-lstm-gates": figure_three,
    }
    for name, builder in builders.items():
        for theme_name, theme in THEMES.items():
            path = OUT / f"{name}-{theme_name}.svg"
            path.write_text(builder(theme), encoding="utf-8")
            print(f"wrote {path}")


if __name__ == "__main__":
    main()
