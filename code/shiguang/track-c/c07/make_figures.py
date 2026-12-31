"""C7 书内图（纯 Python 生成 SVG，不依赖 matplotlib）：

- fig-c07-1-memory-ledger：7B 混合精度 Adam 的 112 GB 模型状态拆解（横条），
  以及 8 卡下 DP / ZeRO-1 / ZeRO-2 / ZeRO-3 每卡模型状态横条与 24 GB 预算线；
- fig-c07-2-parallel-split：DP / TP / PP / ZeRO 四种切法“切什么”的几何示意。
"""

from __future__ import annotations

from pathlib import Path

THEMES = {
    "light": {
        "bg": "#ffffff",
        "panel": "#f8fafc",
        "fg": "#1f2937",
        "muted": "#6b7280",
        "border": "#cbd5e1",
        "grid": "#e2e8f0",
        "bars": ["#2563eb", "#0891b2", "#7c3aed", "#d97706", "#be123c"],
        "line": "#dc2626",
        "on_bar": "#ffffff",
        "on_bar_alt": "#0f172a",
    },
    "dark": {
        "bg": "#0f172a",
        "panel": "#111827",
        "fg": "#f1f5f9",
        "muted": "#94a3b8",
        "border": "#334155",
        "grid": "#1e293b",
        "bars": ["#60a5fa", "#22d3ee", "#a78bfa", "#fbbf24", "#fb7185"],
        "line": "#f87171",
        "on_bar": "#0f172a",
        "on_bar_alt": "#ffffff",
    },
}

FONT = "Microsoft YaHei, SimHei, PingFang SC, Noto Sans CJK SC, DejaVu Sans, sans-serif"


def _esc(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def _rect(
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str,
    stroke: str = "none",
    rx: float = 3,
) -> str:
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
        f'rx="{rx}" fill="{fill}" stroke="{stroke}"/>'
    )


def _text(
    x: float,
    y: float,
    s: str,
    size: int,
    fill: str,
    weight: str = "normal",
    anchor: str = "start",
) -> str:
    return (
        f'<text x="{x:g}" y="{y:g}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
        f'font-family="{FONT}">{_esc(s)}</text>'
    )


def _line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    stroke: str,
    width: float = 1.5,
    dash: str = "",
) -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" '
        f'stroke="{stroke}" stroke-width="{width}"{d}/>'
    )


def memory_ledger_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="470" viewBox="0 0 960 470">',
        _rect(0, 0, 960, 470, t["bg"]),
        _text(24, 34, "7B 混合精度 Adam：模型状态 112 GB，8 卡下每卡模型状态", 18, t["fg"], "bold"),
        _text(
            24,
            56,
            "构造算例（十进制 GB）：16 B/参数 = 2 参数 + 2 梯度 + 4 主权重 + 4 m + 4 v",
            12,
            t["muted"],
        ),
        "",
        _text(60, 92, "一份模型状态拆解（GB）", 14, t["fg"], "bold"),
    ]
    segs = [
        ("参数 2 B", 14, 0, 102),
        ("梯度 2 B", 14, 1, 150),
        ("FP32 主权重 4 B", 28, 2, 198),
        ("Adam m 4 B", 28, 3, 246),
        ("Adam v 4 B", 28, 4, 294),
    ]
    for label, val, color_i, y in segs:
        parts.append(_rect(60, y, 260, 42, t["bars"][color_i], t["border"], 4))
        parts.append(_text(74, y + 26, label, 13, t["on_bar"]))
        parts.append(_text(306, y + 26, str(val), 13, t["on_bar"], "bold", "end"))
    parts.append(_text(60, 368, "合计 112 GB（≈ 104 GiB；未算激活）", 14, t["fg"], "bold"))
    parts.append("")
    parts.append(_text(520, 92, "8 卡下每卡模型状态（GB）", 14, t["fg"], "bold"))
    parts.append(_line(520, 120, 900, 120, t["grid"], 1))
    rows = [
        ("DP / ZeRO-0", 112.0, 336.0, "112 GB", t["bars"][0], 124),
        ("ZeRO-1", 38.5, 115.5, "38.5 GB", t["bars"][2], 174),
        ("ZeRO-2", 26.25, 78.75, "26.25 GB", t["bars"][2], 224),
        ("ZeRO-3", 14.0, 42.0, "14 GB", t["bars"][1], 274),
    ]
    for label, _gb, bar_w, txt, color, y in rows:
        parts.append(_text(512, y + 18, label, 12, t["fg"], anchor="end"))
        parts.append(_rect(520, y, bar_w, 28, color, t["border"], 3))
        parts.append(_text(520 + bar_w + 6, y + 19, txt, 12, t["fg"]))
    parts.append(_line(592, 112, 592, 322, t["line"], 2, "8 5"))
    parts.append(_text(598, 110, "单卡 24 GB 预算线", 12, t["line"], "bold"))
    parts.append("")
    parts.append(
        _text(
            24,
            454,
            "读法：ZeRO-1/2 仍高于 24 GB 线；ZeRO-3 模型状态 14 GB，"
            "加激活粗估与余量才可能过线（纸面估算，非实测）。",
            12,
            t["muted"],
        )
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def parallel_split_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="520" viewBox="0 0 960 520">',
        _rect(0, 0, 960, 520, t["bg"]),
        _text(24, 34, "四种切法到底切什么（几何示意，非真实维度）", 18, t["fg"], "bold"),
        _text(
            24,
            56,
            "每格画一张卡里放什么；文字含义（每步通信、省哪笔账、适用场景）见正文对比表",
            12,
            t["muted"],
        ),
        "",
    ]

    def panel(x: int, y: int, title: str, subtitle: str) -> None:
        parts.append(_rect(x, y, 420, 200, t["panel"], t["border"], 8))
        parts.append(_text(x + 14, y + 26, title, 14, t["fg"], "bold"))
        parts.append(_text(x + 14, y + 46, subtitle, 11, t["muted"]))

    # DP
    panel(40, 84, "DP 数据并行", "每卡一份完整模型；数据分成不同批")
    for i in range(4):
        cx = 58 + i * 98
        color = t["bars"][0] if i % 2 == 0 else t["bars"][1]
        parts.append(_rect(cx, 150, 88, 52, color, t["border"], 4))
        parts.append(_text(cx + 44, 174, f"GPU{i}", 11, t["on_bar"], "bold", "middle"))
        parts.append(_text(cx + 44, 192, "整模型", 11, t["on_bar"], anchor="middle"))
        parts.append(_text(cx + 44, 222, f"批 {i}", 11, t["fg"], anchor="middle"))

    # TP
    panel(500, 84, "TP 张量并行", "同一层矩阵按列/行、按 head 切开")
    for i in range(4):
        cx = 518 + i * 98
        parts.append(_rect(cx, 150, 88, 52, t["panel"], t["border"], 4))
        parts.append(_rect(cx + 6 + i * 19, 160, 16, 32, t["bars"][2], "none", 2))
        parts.append(_text(cx + 44, 222, "1/4 权重", 11, t["fg"], anchor="middle"))
    parts.append(_text(906, 162, "层内切开", 11, t["muted"], anchor="end"))

    # PP
    panel(40, 318, "PP 流水线并行", "按层切成阶段，micro-batch 流过")
    for i in range(4):
        cx = 58 + i * 98
        parts.append(_rect(cx, 384, 88, 52, t["bars"][3], t["border"], 4))
        parts.append(_text(cx + 44, 412, f"阶段 {i + 1}", 11, t["on_bar"], "bold", "middle"))
        parts.append(
            _text(cx + 44, 456, f"层 {i * 8 + 1}-{i * 8 + 8}", 11, t["fg"], anchor="middle")
        )
        if i < 3:
            parts.append(_line(cx + 88, 410, cx + 96, 410, t["muted"], 1.5))

    # ZeRO
    panel(500, 318, "ZeRO", "数据并行组内把优化器状态/梯度/参数分片")
    for i in range(4):
        cx = 518 + i * 98
        parts.append(_rect(cx, 384, 88, 52, t["panel"], t["border"], 4))
        parts.append(_rect(cx + 8, 392, 72, 12, t["bars"][4], "none", 2))
        parts.append(_rect(cx + 8, 408, 72, 12, t["bars"][2], "none", 2))
        parts.append(_text(cx + 44, 456, f"分片 {i} / 4", 11, t["fg"], anchor="middle"))
    parts.append(_text(906, 426, "沿 DP 组分片", 11, t["muted"], anchor="end"))

    parts.append("")
    parts.append(
        _text(
            24,
            506,
            "关键区别：DP 每卡模型完整；TP 切层内；PP 切层间；ZeRO 在数据并行组内分片，不切层。",
            12,
            t["muted"],
        )
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def figures_output_dir(root: Path | None = None) -> Path:
    """仓库内运行写入书内图目录；浅路径或不在仓库内时回退 exports/。"""
    base = root if root is not None else Path(__file__).resolve().parent
    if len(base.parents) > 3:
        book_dir = base.parents[3] / "book" / "track-c" / "assets" / "images" / "c07"
        if book_dir.parent.exists():
            return book_dir
    return base / "exports"


def write_all(out: Path | None = None) -> list[Path]:
    target = out if out is not None else figures_output_dir()
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, fn in (
        ("fig-c07-1-memory-ledger", memory_ledger_svg),
        ("fig-c07-2-parallel-split", parallel_split_svg),
    ):
        for theme in ("light", "dark"):
            path = target / f"{name}-{theme}.svg"
            path.write_text(fn(theme), encoding="utf-8")
            written.append(path)
    return written


if __name__ == "__main__":
    for p in write_all():
        print(p)
