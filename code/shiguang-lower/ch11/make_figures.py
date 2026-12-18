"""生成第 11 章图 11.1–11.4 的 light/dark SVG 底稿。

用法：在本目录执行 `python make_figures.py`；输出写到
`book/assets/images/chl11/`。图 11.5 是正文 Mermaid，不在此脚本。

脚本用标准库拼矩形、文字、折线与箭头；提交的 SVG 是同一结构的校准版，
读者可用本脚本重生成底稿。图中的 loss/ppl 是趋势示意，不是本机读数；
真实读数由 `main.py prepare/train/eval` 写出后回填。
"""

from __future__ import annotations

from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "book" / "assets" / "images" / "chl11"

LIGHT = {
    "bg": "#ffffff",
    "title": "#111827",
    "text": "#374151",
    "muted": "#6b7280",
    "line": "#cbd5e1",
    "blue": "#3b82f6",
    "blue_fill": "#eef2ff",
    "green": "#16a34a",
    "green_fill": "#dcfce7",
    "amber": "#d97706",
    "amber_fill": "#fef3c7",
    "red": "#dc2626",
    "red_fill": "#fee2e2",
}
DARK = {
    "bg": "#0f172a",
    "title": "#f8fafc",
    "text": "#e5e7eb",
    "muted": "#94a3b8",
    "line": "#334155",
    "blue": "#60a5fa",
    "blue_fill": "#172554",
    "green": "#22c55e",
    "green_fill": "#052e16",
    "amber": "#f59e0b",
    "amber_fill": "#451a03",
    "red": "#f87171",
    "red_fill": "#450a0a",
}


def _head(p: dict, width: int, height: int, label: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">',
        f'<rect width="{width}" height="{height}" fill="{p["bg"]}"/>',
    ]


def fig1(p: dict) -> str:
    body = _head(p, 960, 360, "P2 语料漏斗：12000 到 6720/840/840")
    body.append(
        f'<text x="36" y="44" font-family="sans-serif" font-size="22" font-weight="700" fill="{p["title"]}">P2 语料漏斗（设计值）</text>'
    )
    body.append(
        f'<text x="36" y="70" font-family="sans-serif" font-size="14" fill="{p["muted"]}">去重先于切分；数字以 prepare 复跑为准</text>'
    )
    stages = [
        ("原始", "12,000", "三条合成来源"),
        ("许可过滤", "10,800", "−1,200"),
        ("清洗", "10,200", "−600"),
        ("精确去重", "9,600", "−600"),
        ("近重复", "8,400", "−1,200"),
        ("切分", "6,720/840/840", "80/10/10"),
    ]
    x = 74
    for index, (name, value, note) in enumerate(stages):
        body.append(
            f'<rect x="{x}" y="120" width="130" height="86" rx="10" fill="{p["blue_fill"]}" stroke="{p["blue"]}"/>'
        )
        body.append(
            f'<text x="{x + 65}" y="150" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="700" fill="{p["title"]}">{escape(name)}</text>'
        )
        body.append(
            f'<text x="{x + 65}" y="176" text-anchor="middle" font-family="sans-serif" font-size="18" font-weight="700" fill="{p["title"]}">{escape(value)}</text>'
        )
        body.append(
            f'<text x="{x + 65}" y="194" text-anchor="middle" font-family="sans-serif" font-size="11" fill="{p["muted"]}">{escape(note)}</text>'
        )
        if index < len(stages) - 1:
            body.append(
                f'<path d="M{x + 132} 163 H{x + 150}" stroke="{p["muted"]}" stroke-width="2" fill="none"/>'
            )
        x += 150
    body.append(
        f'<text x="36" y="260" font-family="sans-serif" font-size="13" fill="{p["text"]}">一条样本=一条商品记录；128 token 截断/pad；不跨记录拼接。</text>'
    )
    body.append(
        f'<text x="36" y="286" font-family="sans-serif" font-size="13" fill="{p["text"]}">tokenizer 只在 train 上训练；近重复阈值 0.9。</text>'
    )
    body.append(
        f'<text x="36" y="326" font-family="sans-serif" font-size="12" fill="{p["muted"]}">合成教学数据；不是平台真实商品文本/规模；无真实 PII。</text>'
    )
    body.append("</svg>")
    return "\n".join(body)


def fig2(p: dict) -> str:
    body = _head(p, 960, 420, "词表大小与 embedding 参数取舍")
    body.append(
        f'<text x="36" y="44" font-family="sans-serif" font-size="22" font-weight="700" fill="{p["title"]}">词表大小：压缩率与 embedding 参数的取舍</text>'
    )
    body.append(
        f'<text x="36" y="70" font-family="sans-serif" font-size="14" fill="{p["muted"]}">d_model=352；参数量=vocab × 352；tokens/char 按复跑回填</text>'
    )
    body.append(f'<line x1="150" y1="100" x2="150" y2="300" stroke="{p["line"]}"/>')
    body.append(f'<line x1="150" y1="300" x2="840" y2="300" stroke="{p["line"]}"/>')
    for x, label, value, height, chosen in [
        (190, "2,048", "0.72M", 55, False),
        (400, "4,096", "1.44M", 110, True),
        (610, "8,192", "2.88M", 200, False),
    ]:
        fill = p["green_fill"] if chosen else p["blue_fill"]
        stroke = p["green"] if chosen else p["blue"]
        body.append(
            f'<rect x="{x}" y="{300 - height}" width="130" height="{height}" rx="8" fill="{fill}" stroke="{stroke}"/>'
        )
        body.append(
            f'<text x="{x + 65}" y="{292 - height}" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="700" fill="{p["title"]}">{value}</text>'
        )
        body.append(
            f'<text x="{x + 65}" y="326" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="700" fill="{p["title"]}">{label}</text>'
        )
        if chosen:
            body.append(
                f'<rect x="{x}" y="112" width="130" height="26" rx="13" fill="{p["green"]}"/>'
            )
            body.append(
                f'<text x="{x + 65}" y="130" text-anchor="middle" font-family="sans-serif" font-size="13" font-weight="700" fill="{p["bg"]}">本章选择</text>'
            )
    body.append(
        f'<text x="36" y="382" font-family="sans-serif" font-size="13" fill="{p["text"]}">不同 tokenizer 的 ppl 不可直接比；只比 tokens/char、&lt;unk&gt;、bits/byte。</text>'
    )
    body.append("</svg>")
    return "\n".join(body)


def fig3(p: dict) -> str:
    body = _head(p, 960, 420, "train/val loss 与过拟合区间示意")
    body.append(
        f'<text x="36" y="44" font-family="sans-serif" font-size="22" font-weight="700" fill="{p["title"]}">train / val loss：什么时候该停</text>'
    )
    body.append(
        f'<text x="36" y="70" font-family="sans-serif" font-size="14" fill="{p["muted"]}">示意图；真实读数按本机复跑回填</text>'
    )
    body.append(f'<rect x="610" y="96" width="250" height="224" fill="{p["red_fill"]}"/>')
    body.append(f'<line x1="120" y1="96" x2="120" y2="320" stroke="{p["line"]}"/>')
    body.append(f'<line x1="120" y1="320" x2="860" y2="320" stroke="{p["line"]}"/>')
    body.append(
        f'<polyline points="140,140 220,175 300,205 380,228 460,246 540,260 620,272 700,282 780,290 840,296" fill="none" stroke="{p["blue"]}" stroke-width="3"/>'
    )
    body.append(
        f'<polyline points="140,140 220,172 300,200 380,220 460,234 540,240 610,236 680,224 760,216 840,214" fill="none" stroke="{p["red"]}" stroke-width="3"/>'
    )
    body.append(f'<circle cx="610" cy="236" r="6" fill="{p["red"]}"/>')
    body.append(
        f'<text x="622" y="92" font-family="sans-serif" font-size="13" font-weight="700" fill="{p["red"]}">best checkpoint</text>'
    )
    body.append(
        f'<text x="36" y="400" font-family="sans-serif" font-size="12" fill="{p["muted"]}">没有明显过拟合就如实写；不用“必须看到 val 回升”当验收线。</text>'
    )
    body.append("</svg>")
    return "\n".join(body)


def fig4(p: dict) -> str:
    body = _head(p, 960, 400, "温度与 top-k 采样示意")
    body.append(
        f'<text x="36" y="44" font-family="sans-serif" font-size="22" font-weight="700" fill="{p["title"]}">采样：温度与 top-k 在改什么</text>'
    )
    body.append(
        f'<text x="36" y="70" font-family="sans-serif" font-size="14" fill="{p["muted"]}">温度缩放 logits；top-k 截断长尾；temperature=0 走贪心</text>'
    )
    for base, title, heights in [
        (60, "原分布", [110, 70, 45, 30, 18, 10]),
        (360, "温度 0.5：更尖", [170, 90, 48, 20, 8, 4]),
        (660, "top-k=3：截断", [110, 70, 45, 18, 10, 4]),
    ]:
        body.append(
            f'<text x="{base + 120}" y="104" text-anchor="middle" font-family="sans-serif" font-size="13" font-weight="700" fill="{p["title"]}">{escape(title)}</text>'
        )
        body.append(f'<line x1="{base}" y1="320" x2="{base + 240}" y2="320" stroke="{p["line"]}"/>')
        for index, height in enumerate(heights):
            fill = p["blue"] if index < 3 else p["muted"]
            if base == 660 and index >= 3:
                fill = p["line"]
            body.append(
                f'<rect x="{base + 15 + index * 36}" y="{320 - height}" width="24" height="{height}" fill="{fill}"/>'
            )
    body.append(
        f'<text x="36" y="380" font-family="sans-serif" font-size="12" fill="{p["muted"]}">图是示意；真实分布与样例以 runs/&lt;run_id&gt;/samples.jsonl 为准。</text>'
    )
    body.append("</svg>")
    return "\n".join(body)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, builder in (
        ("fig-11-1-corpus-funnel", fig1),
        ("fig-11-2-vocab-tradeoff", fig2),
        ("fig-11-3-loss-curves", fig3),
        ("fig-11-4-sampling", fig4),
    ):
        for theme_name, palette in (("light", LIGHT), ("dark", DARK)):
            (OUT / f"{name}-{theme_name}.svg").write_text(builder(palette), encoding="utf-8")
    print(f"wrote 8 SVGs to {OUT}")


if __name__ == "__main__":
    main()
