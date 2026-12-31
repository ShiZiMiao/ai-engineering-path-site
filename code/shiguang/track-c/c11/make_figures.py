"""C11 书内图（纯 Python 字符串模板生成 SVG，不依赖 matplotlib）：

- fig-c11-1-comm-overlap：通信开销与优化——三条时间线对照：
  ① 串行：计算与通信不重叠；② 重叠 + 梯度分桶：暴露通信缩短；
  ③ 梯度累积 × 4：4 个 micro-batch 只做 1 次梯度通信，但更新频率下降。
- fig-c11-2-fault-efficiency：两栏——左：故障时间线与 checkpoint 恢复；
  右：checkpoint 间隔与总成本取舍曲线（保存开销 ↑ / 丢失重算 ↓）。
"""

from __future__ import annotations

from pathlib import Path

W = 1180
H_TIMELINE = 640
H_FAULT = 560
BG = {"light": "#ffffff", "dark": "#0f172a"}
FG = {"light": "#1f2933", "dark": "#e2e8f0"}
MUTED = {"light": "#52606d", "dark": "#cbd5e1"}
LINE = {"light": "#52606d", "dark": "#cbd5e1"}
ACCENT = {"light": "#2f6f9f", "dark": "#7dd3fc"}
COMPUTE_FILL = {"light": "#dbeafe", "dark": "#1e3a5f"}
COMPUTE_STROKE = {"light": "#2f6f9f", "dark": "#7dd3fc"}
COMM_FILL = {"light": "#ffe8cc", "dark": "#5a3410"}
COMM_STROKE = {"light": "#b45309", "dark": "#fdba74"}
EXPOSED_FILL = {"light": "#fecaca", "dark": "#5b1a1a"}
EXPOSED_STROKE = {"light": "#b91c1c", "dark": "#fca5a5"}
OK_FILL = {"light": "#dcfce7", "dark": "#14532d"}
OK_STROKE = {"light": "#2f7d4f", "dark": "#86efac"}
CARD = {
    "light": [("#eef6ff", "#2f6f9f"), ("#fdf2f8", "#9d174d"), ("#f0fdf4", "#2f7d4f")],
    "dark": [("#1e293b", "#94a3b8")] * 3,
}
NOTE_FILL = {"light": "#f8fafc", "dark": "#111a2e"}
NOTE_STROKE = {"light": "#94a3b8", "dark": "#64748b"}
FONT = "Noto Sans SC, Source Han Sans SC, Microsoft YaHei, sans-serif"

TIMELINE_NOTES = [
    (
        "延迟 vs 带宽",
        [
            "小消息：时间约 α（延迟主导）",
            "大消息：时间约 S/B（带宽主导）",
            "Ring All-Reduce：2(N−1)/N·S",
            "Reduce-Scatter / All-Gather 各约 (N−1)/N·S",
            "TP 通信频繁留单机内；DP/PP 可跨机",
        ],
    ),
    (
        "暴露通信是什么",
        [
            "暴露通信 = 没被计算掩盖的通信",
            "通信占比 = 暴露通信 / 迭代时间",
            "重叠能把部分通信藏进计算空隙",
            "分桶把大量小消息合成大消息",
            "梯度累积摊薄梯度通信频次",
        ],
    ),
    (
        "代价与边界",
        [
            "压缩省带宽但引入数值误差/收敛风险",
            "分桶增加峰值显存与首桶延迟",
            "累积改变全局批与更新频率",
            "重叠受依赖与带宽竞争限制",
            "纸面模型：不是 NCCL 实测，未验证",
        ],
    ),
]

FAULT_NOTES = [
    (
        "checkpoint 必存内容",
        [
            "模型权重 + 优化器状态（含主权重 m/v）",
            "学习率调度器 + RNG 状态",
            "数据加载器位置 / 已消费样本",
            "步数 / 配置与版本",
            "分片元数据（恢复重切分所需）",
            "原子写 + 校验；多份保留不覆盖唯一副本",
        ],
    ),
    (
        "故障与恢复",
        [
            "故障类型：硬件、通信超时、OOM/NaN、IO、抢占",
            "慢节点（Straggler）：最慢者拖住同步步调",
            "恢复流程：检测→重排→加载→校验→续训",
            "恢复后核对步数 / 数据位置 / RNG",
            "弹性容错：节点数变要重切分与调批",
            "toy 模拟不是真实存储或集群",
        ],
    ),
    (
        "效率拆解与口径",
        [
            "T_iter = 计算 + 暴露通信 + 数据 IO + 同步 + 气泡 + checkpoint 摊销",
            "吞吐 = tokens/s（区分全局与每卡）",
            "扩展效率 E(K)=(T_1/T_K)/K，写清强/弱扩展与基线",
            "MFU = 有效 FLOPs/s ÷ 整集群峰值 FLOPs/s，6P/6PD 是粗估",
            "扩展效率下降时加卡值不值看总吞吐",
        ],
    ),
]


def _theme(name: str) -> dict:
    return {
        "bg": BG[name],
        "fg": FG[name],
        "muted": MUTED[name],
        "line": LINE[name],
        "accent": ACCENT[name],
        "compute_fill": COMPUTE_FILL[name],
        "compute_stroke": COMPUTE_STROKE[name],
        "comm_fill": COMM_FILL[name],
        "comm_stroke": COMM_STROKE[name],
        "exposed_fill": EXPOSED_FILL[name],
        "exposed_stroke": EXPOSED_STROKE[name],
        "ok_fill": OK_FILL[name],
        "ok_stroke": OK_STROKE[name],
        "cards": CARD[name],
        "note_fill": NOTE_FILL[name],
        "note_stroke": NOTE_STROKE[name],
    }


def _text(
    x: float,
    y: float,
    s: str,
    theme: dict,
    size: float = 11,
    anchor: str = "start",
    weight: str = "400",
    fill: str | None = None,
) -> str:
    color = fill or theme["fg"]
    return (
        f'  <text x="{x:g}" y="{y:g}" font-family="{FONT}" font-size="{size:g}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{s}</text>'
    )


def _notes(theme_name: str, y: int, notes: list[tuple[str, list[str]]]) -> list[str]:
    theme = _theme(theme_name)
    out: list[str] = []
    for (title, items), x in zip(notes, (40, 415, 790)):
        out.append(
            f'  <rect x="{x}" y="{y}" width="350" height="130" rx="10" fill="{theme["note_fill"]}" '
            f'stroke="{theme["note_stroke"]}" stroke-dasharray="6 4"/>'
        )
        out.append(_text(x + 175, y + 22, title, theme, 11, "middle", "700"))
        for i, line in enumerate(items):
            out.append(_text(x + 175, y + 42 + i * 16, line, theme, 8.5, "middle", "400", theme["muted"]))
    return out


def _block(x: float, y: float, w: float, h: float, fill: str, stroke: str) -> str:
    return (
        f'  <rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="4" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="1.5"/>'
    )


def _timeline_svg(theme_name: str) -> str:
    """三行时间线：串行 / 重叠+分桶 / 梯度累积；每行都处理同样 4 个 micro-batch 的窗口。"""
    theme = _theme(theme_name)
    x0 = 40.0
    scale = 88.0
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H_TIMELINE}" viewBox="0 0 {W} {H_TIMELINE}" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">通信开销与优化时间线（{theme_name}）</title>',
        '  <desc id="desc">三条时间线对照：串行计算与通信、重叠与分桶缩短暴露通信、梯度累积摊薄梯度通信频次；'
        "全部为纸面模型示意，不是 NCCL 实测。</desc>",
        f'  <rect width="{W}" height="{H_TIMELINE}" fill="{theme["bg"]}"/>',
        _text(40, 42, "通信开销与优化：同一窗口的三条时间线", theme, 22, "start", "700"),
        _text(
            40,
            68,
            "每行都处理同样 4 个 micro-batch；蓝色=计算，橙色=通信，红色=暴露通信（没被计算掩盖的那段）；纸面示意，非 NCCL 实测。",
            theme,
            11,
            "start",
            "400",
            theme["muted"],
        ),
    ]
    row_titles = [
        "① 串行：计算与通信不重叠（每个 micro-batch 后等通信）",
        "② 通信与计算重叠 + 梯度分桶（梯度通信消息更少；TP/PP 激活通信可部分重叠）",
        "③ 梯度累积 × 4（4 个 micro-batch 合并 1 次更新：激活通信仍 4 次，梯度通信 1 次）",
    ]
    for title, y in zip(row_titles, (150, 270, 390)):
        lines.append(_text(x0, y - 12, title, theme, 12, "start", "700"))
        lines.append(
            f'  <line x1="40" y1="{y + 62}" x2="1140" y2="{y + 62}" stroke="{theme["line"]}" '
            'stroke-width="1" stroke-dasharray="3 3"/>'
        )

    # Row 1: serial: compute 1.5 + comm 1.0, x4
    y = 150
    t = 0.0
    for i in range(4):
        cx = x0 + t * scale
        lines.append(_block(cx, y, 1.5 * scale, 44, theme["compute_fill"], theme["compute_stroke"]))
        lines.append(_text(cx + 0.75 * scale, y + 26, f"计算 {i + 1}", theme, 9, "middle", "700"))
        t += 1.5
        mx = x0 + t * scale
        lines.append(_block(mx, y, 1.0 * scale, 44, theme["exposed_fill"], theme["exposed_stroke"]))
        lines.append(_text(mx + 0.5 * scale, y + 26, "通信", theme, 9, "middle", "700"))
        t += 1.0
    lines.append(
        _text(x0 + t * scale + 8, y + 28, f"共 {t:g} 单位", theme, 10, "start", "700", theme["exposed_stroke"])
    )

    # Row 2: overlap + bucket: per micro-batch compute 1.5, overlapped comm inside, exposed 0.35
    y = 270
    t = 0.0
    for i in range(4):
        cx = x0 + t * scale
        lines.append(_block(cx, y, 1.5 * scale, 44, theme["compute_fill"], theme["compute_stroke"]))
        lines.append(_text(cx + 0.75 * scale, y + 26, f"计算 {i + 1}", theme, 9, "middle", "700"))
        lines.append(_block(cx + 0.75 * scale, y + 30, 0.75 * scale, 14, theme["comm_fill"], theme["comm_stroke"]))
        t += 1.5
        ex = x0 + t * scale
        lines.append(_block(ex, y, 0.35 * scale, 44, theme["exposed_fill"], theme["exposed_stroke"]))
        t += 0.35
    lines.append(_text(x0 + t * scale + 8, y + 28, f"共 {t:g} 单位", theme, 10, "start", "700", theme["ok_stroke"]))
    lines.append(
        _text(
            40,
            y + 70,
            "细橙条=被计算掩盖的通信；红条=仍暴露的部分。重叠有上限，反向尾部通常藏不满。",
            theme,
            9,
            "start",
            "400",
            theme["muted"],
        )
    )

    # Row 3: grad accum x4: 4 micro-batch computes then one gradient comm
    y = 390
    t = 0.0
    for i in range(4):
        cx = x0 + t * scale
        lines.append(_block(cx, y, 1.5 * scale, 44, theme["compute_fill"], theme["compute_stroke"]))
        lines.append(_text(cx + 0.75 * scale, y + 26, f"微批 {i + 1}", theme, 9, "middle", "700"))
        t += 1.5
    gx = x0 + t * scale
    lines.append(_block(gx, y, 1.0 * scale, 44, theme["exposed_fill"], theme["exposed_stroke"]))
    lines.append(_text(gx + 0.5 * scale, y + 26, "梯度通信×1", theme, 9, "middle", "700"))
    t += 1.0
    lines.append(_text(x0 + t * scale + 8, y + 28, f"共 {t:g} 单位", theme, 10, "start", "700", theme["ok_stroke"]))
    lines.append(
        _text(
            40,
            y + 70,
            "代价：更新频率降为 1/4、全局批变大（需配合学习率等调整，回链第 39 章/C0）；激活通信（TP/PP）并不会被摊薄。",
            theme,
            9,
            "start",
            "400",
            theme["muted"],
        )
    )

    lines.append(_text(40, 486, "时间 →", theme, 10, "start", "700", theme["accent"]))
    lines.append(
        _text(1140, 486, "图示比例仅作机制示意；具体数值以本机输出为准", theme, 9, "end", "400", theme["muted"])
    )
    lines += _notes(theme_name, 500, TIMELINE_NOTES)
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _fault_efficiency_svg(theme_name: str) -> str:
    """两栏：左=故障时间线与 checkpoint 恢复；右=checkpoint 间隔与总成本取舍曲线。"""
    theme = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H_FAULT}" viewBox="0 0 {W} {H_FAULT}" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">容错恢复与 checkpoint 间隔取舍（{theme_name}）</title>',
        '  <desc id="desc">左：故障时间线与 checkpoint 恢复（保存 → 故障 → 停机 → 加载最近存档 → 重算丢失步 → 续训）；'
        "右：checkpoint 间隔太短保存开销高、太长丢失重算多，总成本有最优点。全部为 toy 模拟示意。</desc>",
        f'  <rect width="{W}" height="{H_FAULT}" fill="{theme["bg"]}"/>',
        _text(40, 42, "容错恢复与 checkpoint 间隔取舍", theme, 22, "start", "700"),
        _text(
            40,
            68,
            "左：一次故障的恢复时间线；右：间隔越短保存越频繁、间隔越长故障丢步越多——总成本有最优点。toy 模拟示意，不是真实集群。",
            theme,
            11,
            "start",
            "400",
            theme["muted"],
        ),
    ]
    for i, x in enumerate((60, 620)):
        fill, stroke = theme["cards"][i]
        lines.append(
            f'  <rect x="{x}" y="100" width="500" height="270" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )

    # Left panel: timeline
    x = 60
    lines.append(_text(x + 250, 126, "左：故障时间线（checkpoint 恢复闭环）", theme, 12, "middle", "700"))
    steps = [
        ("步20保存", "保存完成"),
        ("步40保存", "最近完整存档"),
        ("步55故障", "故障注入"),
        ("停机+重排", "downtime"),
        ("加载步40", "恢复校验"),
        ("重算15步", "回滚重算"),
        ("续训到200", "完成"),
    ]
    y_line = 230
    x_first, x_last = 90.0, 520.0
    gap = (x_last - x_first) / (len(steps) - 1)
    lines.append(
        f'  <line x1="{x_first:g}" y1="{y_line}" x2="{x_last:g}" y2="{y_line}" stroke="{theme["line"]}" stroke-width="2"/>'
    )
    for i, (title, sub) in enumerate(steps):
        cx = x_first + i * gap
        if i in (0, 1):
            fill, stroke = theme["ok_fill"], theme["ok_stroke"]
        elif i in (2, 3):
            fill, stroke = theme["exposed_fill"], theme["exposed_stroke"]
        else:
            fill, stroke = theme["compute_fill"], theme["compute_stroke"]
        lines.append(f'  <circle cx="{cx:.1f}" cy="{y_line}" r="7" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        lines.append(_text(float(f"{cx:.1f}"), y_line - 16, title, theme, 9, "middle", "700"))
        lines.append(_text(float(f"{cx:.1f}"), y_line + 24, sub, theme, 8, "middle", "400", theme["muted"]))
    lines.append(
        _text(
            x + 250,
            340,
            "丢步 = 55 − 40 = 15；总时间 += 停机 + 恢复 + 15 步重算 + 保存开销",
            theme,
            9,
            "middle",
            "700",
            theme["accent"],
        )
    )
    lines.append(
        _text(
            x + 250,
            358,
            "恢复后校验：分片元数据 / 步数 / 数据位置 / RNG 一致",
            theme,
            8.5,
            "middle",
            "400",
            theme["muted"],
        )
    )

    # Right panel: U-curve (schematic)
    x = 620
    lines.append(_text(x + 250, 126, "右：checkpoint 间隔 → 总成本（示意）", theme, 12, "middle", "700"))
    ox, oy, gw, gh = 680.0, 320.0, 400.0, 160.0
    lines.append(
        f'  <line x1="{ox:g}" y1="{oy:g}" x2="{ox + gw:g}" y2="{oy:g}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    )
    lines.append(
        f'  <line x1="{ox:g}" y1="{oy:g}" x2="{ox:g}" y2="{oy - gh:g}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    )
    lines.append(_text(ox + gw / 2, oy + 22, "checkpoint 间隔（步）→", theme, 9, "middle", "400", theme["muted"]))
    lines.append(_text(ox - 8, oy - gh - 6, "总时间", theme, 9, "start", "400", theme["muted"]))
    pts: list[tuple[float, float]] = []
    for interval in (10, 30, 50, 70, 90, 110, 140, 170, 200):
        save_overhead = 0.15 * (200.0 / interval)
        lost = 0.0007 * (interval**1.5)
        total = 1.0 + save_overhead + lost
        px_pt = ox + (interval - 10) / 190.0 * gw
        py_pt = oy - (total - 0.5) / 3.6 * gh
        pts.append((px_pt, py_pt))
    poly = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    lines.append(f'  <polyline points="{poly}" fill="none" stroke="{theme["accent"]}" stroke-width="2.5"/>')
    lines.append(
        _text(ox + 8, oy - gh + 14, "间隔太短：保存开销 ↑", theme, 8.5, "start", "700", theme["exposed_stroke"])
    )
    lines.append(_text(ox + gw - 6, oy - 24, "间隔太长：丢失重算 ↑", theme, 8.5, "end", "700", theme["exposed_stroke"]))
    min_pt = max(pts, key=lambda p: p[1])
    lines.append(
        f'  <circle cx="{min_pt[0]:.1f}" cy="{min_pt[1]:.1f}" r="4" fill="{theme["ok_fill"]}" stroke="{theme["ok_stroke"]}" stroke-width="2"/>'
    )
    lines.append(_text(min_pt[0], min_pt[1] + 16, "最优点（示意）", theme, 8.5, "middle", "700", theme["ok_stroke"]))
    lines.append(
        _text(
            x + 250,
            358,
            "异步 checkpoint 把保存挪到后台，但有内存/IO 竞争与一致性代价",
            theme,
            8.5,
            "middle",
            "400",
            theme["muted"],
        )
    )
    lines += _notes(theme_name, 396, FAULT_NOTES)
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def output_dir() -> Path:
    here = Path(__file__).resolve()
    # code/shiguang/track-c/c11/make_figures.py -> book/track-c/assets/images/c11
    return here.parents[4] / "book" / "track-c" / "assets" / "images" / "c11"


def main(out: str | None = None) -> list[Path]:
    target = Path(out) if out else output_dir()
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for theme_name, filename, renderer in (
        ("light", "fig-c11-1-comm-overlap-light.svg", _timeline_svg),
        ("dark", "fig-c11-1-comm-overlap-dark.svg", _timeline_svg),
        ("light", "fig-c11-2-fault-efficiency-light.svg", _fault_efficiency_svg),
        ("dark", "fig-c11-2-fault-efficiency-dark.svg", _fault_efficiency_svg),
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
