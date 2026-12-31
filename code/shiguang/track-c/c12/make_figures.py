"""C12 写图工具：纯 Python 字符串模板生成 2 对浅/深 SVG（不依赖 matplotlib）。

- fig-c12-1-engine-kv：左：静态批 vs 连续批 + 分块预填充 + 前缀复用的时间线对照；
  右：分页 KV 块表与连续预留的碎片/并发对照。
- fig-c12-2-quant-spec：左：量化位数/方案与字节、误差的取舍示意；
  右：Speculative Decoding 期望加速随接受率变化（不同草稿长度 γ）与盈亏平衡。
全部是 toy/纸面模型示意，不是真实引擎、真实模型或真机实测。
"""

from __future__ import annotations

from pathlib import Path

W = 1180
H1 = 600
H2 = 600
BG = {"light": "#ffffff", "dark": "#0f172a"}
FG = {"light": "#1f2933", "dark": "#e2e8f0"}
MUTED = {"light": "#52606d", "dark": "#cbd5e1"}
LINE = {"light": "#52606d", "dark": "#cbd5e1"}
ACCENT = {"light": "#2f6f9f", "dark": "#7dd3fc"}
BLUE_FILL = {"light": "#dbeafe", "dark": "#1e3a5f"}
BLUE_STROKE = {"light": "#2f6f9f", "dark": "#7dd3fc"}
ORANGE_FILL = {"light": "#ffe8cc", "dark": "#5a3410"}
ORANGE_STROKE = {"light": "#b45309", "dark": "#fdba74"}
RED_FILL = {"light": "#fecaca", "dark": "#5b1a1a"}
RED_STROKE = {"light": "#b91c1c", "dark": "#fca5a5"}
GREEN_FILL = {"light": "#dcfce7", "dark": "#14532d"}
GREEN_STROKE = {"light": "#2f7d4f", "dark": "#86efac"}
PURPLE_FILL = {"light": "#ede9fe", "dark": "#312e81"}
PURPLE_STROKE = {"light": "#6d28d9", "dark": "#c4b5fd"}
NOTE_FILL = {"light": "#f8fafc", "dark": "#111a2e"}
NOTE_STROKE = {"light": "#94a3b8", "dark": "#64748b"}
CARD = {
    "light": [("#eef6ff", "#2f6f9f"), ("#fdf2f8", "#9d174d")],
    "dark": [("#1e293b", "#94a3b8"), ("#1e293b", "#94a3b8")],
}
FONT = "Noto Sans SC, Source Han Sans SC, Microsoft YaHei, sans-serif"


def _theme(name: str) -> dict:
    return {
        "bg": BG[name],
        "fg": FG[name],
        "muted": MUTED[name],
        "line": LINE[name],
        "accent": ACCENT[name],
        "blue_fill": BLUE_FILL[name],
        "blue_stroke": BLUE_STROKE[name],
        "orange_fill": ORANGE_FILL[name],
        "orange_stroke": ORANGE_STROKE[name],
        "red_fill": RED_FILL[name],
        "red_stroke": RED_STROKE[name],
        "green_fill": GREEN_FILL[name],
        "green_stroke": GREEN_STROKE[name],
        "purple_fill": PURPLE_FILL[name],
        "purple_stroke": PURPLE_STROKE[name],
        "note_fill": NOTE_FILL[name],
        "note_stroke": NOTE_STROKE[name],
        "cards": CARD[name],
    }


def _text(x, y, s, theme, size=11, anchor="start", weight="400", fill=None):
    color = fill or theme["fg"]
    return (
        f'  <text x="{float(x):g}" y="{float(y):g}" font-family="{FONT}" font-size="{float(size):g}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{s}</text>'
    )


def _block(x, y, w, h, fill, stroke, rx=4):
    return (
        f'  <rect x="{float(x):g}" y="{float(y):g}" width="{float(w):g}" height="{float(h):g}" rx="{float(rx):g}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    )


def _engine_kv_svg(theme_name: str) -> str:
    theme = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H1}" viewBox="0 0 {W} {H1}" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">引擎调度与分页 KV 示意（{theme_name}）</title>',
        '  <desc id="desc">左：静态批与连续批/分块预填充/前缀复用的时间线对照；右：分页 KV 块表与连续预留的碎片、并发对照。'
        "toy 模拟示意，不是真实引擎或 GPU 实测。</desc>",
        f'  <rect width="{W}" height="{H1}" fill="{theme["bg"]}"/>',
        _text(40, 42, "引擎调度与分页 KV：等待与碎片省在哪", theme, 22, "start", "700"),
        _text(
            40,
            68,
            "左：同一批请求在静态批/连续批/分块预填充/前缀复用下的时间线；右：分页块表、碎片与并发上限。toy 模拟示意，非真实引擎。",
            theme,
            11,
            "start",
            "400",
            theme["muted"],
        ),
    ]
    for i, x in enumerate((40, 610)):
        fill, stroke = theme["cards"][i]
        lines.append(
            f'  <rect x="{x}" y="95" width="540" height="330" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )

    # 左栏：时间线
    lines.append(_text(310, 122, "左：调度时间线（连续批 + 分块预填充 + 前缀复用）", theme, 12, "middle", "700"))

    # 静态批
    lines.append(_text(60, 158, "静态批：等整批完成才收新请求", theme, 9.5, "start", "700"))
    lines.append(_block(60, 168, 190, 36, theme["blue_fill"], theme["blue_stroke"]))
    lines.append(_text(155, 191, "长请求 prefill/decode", theme, 8.5, "middle", "700"))
    lines.append(_block(250, 168, 170, 36, theme["red_fill"], theme["red_stroke"]))
    lines.append(_text(335, 191, "后续请求等待（队头阻塞）", theme, 8, "middle", "700"))
    lines.append(_block(420, 168, 150, 36, theme["blue_fill"], theme["blue_stroke"]))
    lines.append(_text(495, 191, "下一批才准入", theme, 8.5, "middle", "700"))

    # 连续批
    lines.append(_text(60, 243, "连续批：分步准入、完成即走", theme, 9.5, "start", "700"))
    for bx, bw, label, color in (
        (60, 110, "长请求", "blue"),
        (170, 64, "短1", "green"),
        (234, 64, "短2", "green"),
        (298, 70, "短3", "orange"),
        (368, 70, "短4", "orange"),
    ):
        lines.append(_block(bx, 253, bw, 36, theme[f"{color}_fill"], theme[f"{color}_stroke"]))
        lines.append(_text(bx + bw / 2, 276, label, theme, 8.5, "middle", "700"))
    lines.append(_block(438, 253, 132, 36, theme["blue_fill"], theme["blue_stroke"]))
    lines.append(_text(504, 276, "全部完成更早", theme, 8.5, "middle", "700"))

    # 连续批 + 分块预填充 + 前缀复用
    lines.append(_text(60, 328, "连续批 + 分块预填充 + 前缀复用", theme, 9.5, "start", "700"))
    lines.append(_block(60, 338, 132, 36, theme["blue_fill"], theme["blue_stroke"]))
    lines.append(_text(126, 361, "长 prefill 分块", theme, 8.5, "middle", "700"))
    lines.append(_block(192, 338, 110, 36, theme["green_fill"], theme["green_stroke"]))
    lines.append(_text(247, 361, "decode 不被堵", theme, 8, "middle", "700"))
    lines.append(_block(302, 338, 118, 36, theme["purple_fill"], theme["purple_stroke"]))
    lines.append(_text(361, 361, "相同前缀复用 KV", theme, 8, "middle", "700"))
    lines.append(_block(420, 338, 150, 36, theme["green_fill"], theme["green_stroke"]))
    lines.append(_text(495, 361, "新请求随时并入", theme, 8.5, "middle", "700"))
    lines.append(
        _text(
            60,
            402,
            "分块预填充的代价：首字等待变长、调度更复杂；前缀复用只在相同前缀命中时有收益。",
            theme,
            8.5,
            "start",
            "400",
            theme["muted"],
        )
    )

    # 右栏：分页块表 vs 连续预留
    lines.append(_text(880, 122, "右：分页 KV 块表 vs 连续预留", theme, 12, "middle", "700"))
    gx, gy, cell, gap = 650, 150, 26, 6
    for i in range(24):
        cx = gx + (i % 8) * (cell + gap)
        cy = gy + (i // 8) * (cell + gap)
        if i < 15:
            if i == 6:
                fill, stroke = theme["red_fill"], theme["red_stroke"]
            else:
                fill, stroke = theme["blue_fill"], theme["blue_stroke"]
        else:
            fill, stroke = theme["bg"], theme["line"]
        lines.append(_block(cx, cy, cell, cell, fill, stroke, rx=3))
    lines.append(
        _text(
            gx,
            262,
            "分页：按块分配；红色块=末尾没填满（内部碎片），白块=空闲",
            theme,
            8.2,
            "start",
            "400",
            theme["muted"],
        )
    )
    for i in range(3):
        bx = gx + i * 150
        lines.append(_block(bx, 286, 140, 46, theme["orange_fill"], theme["orange_stroke"]))
        lines.append(_text(bx + 70, 313, f"请求{i + 1} 整块预留", theme, 7.8, "middle", "700"))
    lines.append(
        _text(gx, 356, "连续预留：按最大长度整块占位，空闲多、并发上限低", theme, 8.2, "start", "400", theme["muted"])
    )
    lines.append(
        _text(
            gx,
            382,
            "块越大：内部碎片大、元数据少；块越小：碎片小、块表开销大",
            theme,
            8.2,
            "start",
            "700",
            theme["accent"],
        )
    )

    # 底部注记
    notes = [
        (
            "引擎调度改哪本账",
            [
                "· 连续批：每个 decode 步并入新请求，完成即走",
                "· 分块预填充：长 prefill 切块插入 decode 步，代价是首字等待",
                "· 前缀复用：相同前缀复用已算 KV，命中才有收益",
                "· 调度约束：max_running_seqs、max_batch_tokens",
            ],
        ),
        (
            "分页 KV 改哪本账",
            [
                "· 块表管理逻辑块→物理块，按需分配",
                "· 内部碎片：末尾块没填满；外部碎片：连续预留空洞",
                "· 分页并发上限通常高于整块预留",
                "· toy 模拟：不是真实引擎或 GPU 实测",
            ],
        ),
    ]
    for i, (title, items) in enumerate(notes):
        bx = 40 + i * 570
        lines.append(
            f'  <rect x="{bx}" y="445" width="550" height="130" rx="10" fill="{theme["note_fill"]}" '
            f'stroke="{theme["note_stroke"]}" stroke-dasharray="6 4"/>'
        )
        lines.append(_text(bx + 275, 470, title, theme, 10.5, "middle", "700"))
        for j, item in enumerate(items):
            lines.append(_text(bx + 20, 494 + j * 22, item, theme, 8.6, "start", "400", theme["muted"]))
    lines.append(_text(1140, 592, "toy 模拟/纸面示意，数值以本机输出为准", theme, 8.5, "end", "400", theme["muted"]))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _quant_spec_svg(theme_name: str) -> str:
    theme = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H2}" viewBox="0 0 {W} {H2}" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">量化取舍与 Speculative Decoding 接受率示意（{theme_name}）</title>',
        '  <desc id="desc">左：量化位数与分组方案对应每参数字节和权重相对误差的示意；右：Speculative Decoding 期望加速随接受率变化，'
        "含盈亏平衡线与不同草稿长度。全部为 toy 矩阵/纸面模型示意，不是真实模型效果或真机吞吐。</desc>",
        f'  <rect width="{W}" height="{H2}" fill="{theme["bg"]}"/>',
        _text(40, 42, "量化取舍与 Speculative Decoding 接受率", theme, 22, "start", "700"),
        _text(
            40,
            68,
            "左：位数/分组/离群与字节、误差的取舍；右：接受率 α、草稿长度 γ、草稿成本比如何决定期望加速。toy 矩阵/纸面模型，非真实模型或真机。",
            theme,
            11,
            "start",
            "400",
            theme["muted"],
        ),
    ]
    for i, x in enumerate((40, 610)):
        fill, stroke = theme["cards"][i]
        lines.append(
            f'  <rect x="{x}" y="95" width="540" height="300" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )

    # 左栏：量化方案与字节/误差
    lines.append(_text(310, 122, "左：量化方案与字节/误差（示意，非真实模型）", theme, 12, "middle", "700"))
    ox, oy = 95.0, 355.0
    bars = [
        ("fp16 基线", 2.0, "2.0 B", "0（参照）"),
        ("int8 per-ch", 1.0, "1.0 B", "低"),
        ("fp8 E4M3", 1.0, "1.0 B", "中低"),
        ("int4 per-ch", 0.5, "0.5 B", "中"),
        ("int4 per-tensor", 0.5, "0.5 B", "更高"),
        ("int4 离群列", 0.5, "0.5 B", "显著更高"),
    ]
    for i, (label, bpp, bpp_text, err_text) in enumerate(bars):
        bx = ox - 40 + i * 78
        h = bpp / 2.0 * 165.0
        fill, stroke = (
            (theme["green_fill"], theme["green_stroke"]) if i == 0 else (theme["blue_fill"], theme["blue_stroke"])
        )
        lines.append(_block(bx, oy - h, 54, h, fill, stroke))
        lines.append(_text(bx + 27, oy - h - 8, bpp_text, theme, 8.5, "middle", "700"))
        lines.append(_text(bx + 27, oy + 16, label, theme, 7.4, "middle", "700"))
        lines.append(_text(bx + 27, oy + 32, err_text, theme, 7.4, "middle", "400", theme["muted"]))
    lines.append(
        f'  <line x1="{ox - 50:g}" y1="{oy:g}" x2="{ox + 438:g}" y2="{oy:g}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    )
    lines.append(
        _text(
            310,
            402,
            "字节随位数降；误差随分组/离群变化。输出 cosine ≠ 模型质量",
            theme,
            8.6,
            "middle",
            "700",
            theme["accent"],
        )
    )

    # 右栏：Speculative 曲线
    lines.append(_text(880, 122, "右：期望加速随接受率 α（γ=2/4/6，草稿成本比 0.15）", theme, 12, "middle", "700"))
    gx, gy, gw, gh = 680.0, 340.0, 420.0, 190.0
    lines.append(
        f'  <line x1="{gx:g}" y1="{gy:g}" x2="{gx + gw:g}" y2="{gy:g}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    )
    lines.append(
        f'  <line x1="{gx:g}" y1="{gy:g}" x2="{gx:g}" y2="{gy - gh:g}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    )
    lines.append(_text(gx + gw / 2, gy + 24, "接受率 α →", theme, 9, "middle", "400", theme["muted"]))
    lines.append(_text(gx - 8, gy - gh - 8, "期望加速 →", theme, 9, "start", "400", theme["muted"]))
    ymax = 7.0
    for g in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        px = gx + g * gw
        lines.append(
            f'  <line x1="{px:g}" y1="{gy:g}" x2="{px:g}" y2="{gy + 5:g}" stroke="{theme["line"]}" stroke-width="1"/>'
        )
        label = f"{g:g}"
        lines.append(_text(px, gy + 17, label, theme, 8, "middle", "400", theme["muted"]))
    y1 = gy - (1.0 / ymax) * gh
    lines.append(
        f'  <line x1="{gx:g}" y1="{y1:g}" x2="{gx + gw:g}" y2="{y1:g}" stroke="{theme["red_stroke"]}" '
        'stroke-width="1.5" stroke-dasharray="6 4"/>'
    )
    lines.append(_text(gx + gw - 4, y1 - 6, "盈亏平衡线（加速 = 1）", theme, 8.2, "end", "700", theme["red_stroke"]))

    colors = ["green", "blue", "purple"]
    for idx, (gamma, color) in enumerate(zip((2, 4, 6), colors)):
        pts = []
        for k in range(0, 21):
            a = k / 20.0
            if a == 1.0:
                et = gamma + 1.0
            else:
                et = (1.0 - a ** (gamma + 1)) / (1.0 - a)
            sp = et / (1.0 + gamma * 0.15)
            sp = min(sp, ymax)
            px = gx + a * gw
            py = gy - (sp / ymax) * gh
            pts.append((px, py))
        poly = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        lines.append(
            f'  <polyline points="{poly}" fill="none" stroke="{theme[f"{color}_stroke"]}" stroke-width="2.5"/>'
        )
        lx = gx + 14 + idx * 110
        ly = gy - gh - 8
        lines.append(
            f'  <line x1="{lx:g}" y1="{ly:g}" x2="{lx + 26:g}" y2="{ly:g}" stroke="{theme[f"{color}_stroke"]}" stroke-width="3"/>'
        )
        lines.append(_text(lx + 32, ly + 3, f"γ={gamma}", theme, 8.5, "start", "700"))
    lines.append(
        _text(
            880, 380, "α 低或草稿太贵时曲线落到盈亏平衡线下方：反而变慢", theme, 8.6, "middle", "700", theme["accent"]
        )
    )

    # 底部注记
    notes = [
        (
            "量化要过质量门",
            [
                "· weight-only 量化与训练侧 4-bit 不同",
                "· GPTQ 逐列误差补偿；AWQ 按激活重要度缩放保护",
                "· FP8 用指数/尾数平衡动态范围与精度",
                "· 输出余弦不是模型质量：必须按评测协议复评",
            ],
        ),
        (
            "Speculative 与 TP 的边界",
            [
                "· 期望每步 token = (1−α^(γ+1))/(1−α)（按前缀接受）",
                "· 加速 = 期望 token ÷（1 + γ×草稿成本比）",
                "· 接受率低/草稿太贵时不赚钱；TP 增大通信占比上升",
                "· 纸面模型，不是真机吞吐；真实平台未验证",
            ],
        ),
    ]
    for i, (title, items) in enumerate(notes):
        bx = 40 + i * 570
        lines.append(
            f'  <rect x="{bx}" y="415" width="550" height="150" rx="10" fill="{theme["note_fill"]}" '
            f'stroke="{theme["note_stroke"]}" stroke-dasharray="6 4"/>'
        )
        lines.append(_text(bx + 275, 440, title, theme, 10.5, "middle", "700"))
        for j, item in enumerate(items):
            lines.append(_text(bx + 20, 464 + j * 22, item, theme, 8.6, "start", "400", theme["muted"]))
    lines.append(_text(1140, 586, "toy/纸面示意，数值以本机输出为准", theme, 8.5, "end", "400", theme["muted"]))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def output_dir() -> Path:
    here = Path(__file__).resolve()
    # code/shiguang/track-c/c12/make_figures.py -> book/track-c/assets/images/c12
    return here.parents[4] / "book" / "track-c" / "assets" / "images" / "c12"


def main(out: str | None = None) -> list[Path]:
    target = Path(out) if out else output_dir()
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for theme_name, filename, renderer in (
        ("light", "fig-c12-1-engine-kv-light.svg", _engine_kv_svg),
        ("dark", "fig-c12-1-engine-kv-dark.svg", _engine_kv_svg),
        ("light", "fig-c12-2-quant-spec-light.svg", _quant_spec_svg),
        ("dark", "fig-c12-2-quant-spec-dark.svg", _quant_spec_svg),
    ):
        path = target / filename
        path.write_text(renderer(theme_name), encoding="utf-8", newline="\n")
        written.append(path)
    return written


if __name__ == "__main__":
    import sys

    arg = sys.argv[1] if len(sys.argv) > 1 else None
    for p in main(arg):
        print(p)
