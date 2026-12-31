"""C13 写图工具：纯 Python 字符串模板生成 2 对浅/深 SVG（不依赖 matplotlib）。

- fig-c13-1-distill-prune：左：教师软标签 + 温度对分布平坦度的影响、硬标签 vs KD 的 toy 准确率示意；
  右：稀疏度 vs toy 指标（非结构化/结构化，剪后微调后）与“稀疏≠加速”。
- fig-c13-2-merge-repro：左：任务向量 → soup/SLERP/TIES → 验证集选的同源合并示意；
  右：论文复现等级阶梯（逐位 → 统计 → 趋势 → 仅结论对照）与所需证据。
全部是 toy/构造记录示意，不是真实模型结果、真实论文复现或真机实测。
"""

from __future__ import annotations

from pathlib import Path

W = 1180
H = 620
BG = {"light": "#ffffff", "dark": "#0f172a"}
FG = {"light": "#1f2933", "dark": "#e2e8f0"}
MUTED = {"light": "#52606d", "dark": "#cbd5e1"}
BLUE_FILL = {"light": "#dbeafe", "dark": "#1e3a5f"}
BLUE_STROKE = {"light": "#2f6f9f", "dark": "#7dd3fc"}
ORANGE_FILL = {"light": "#ffe8cc", "dark": "#5a3410"}
ORANGE_STROKE = {"light": "#b45309", "dark": "#fdba74"}
GREEN_FILL = {"light": "#dcfce7", "dark": "#14532d"}
GREEN_STROKE = {"light": "#2f7d4f", "dark": "#86efac"}
PURPLE_FILL = {"light": "#ede9fe", "dark": "#312e81"}
PURPLE_STROKE = {"light": "#6d28d9", "dark": "#c4b5fd"}
RED_FILL = {"light": "#fecaca", "dark": "#5b1a1a"}
RED_STROKE = {"light": "#b91c1c", "dark": "#fca5a5"}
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
        "blue_fill": BLUE_FILL[name],
        "blue_stroke": BLUE_STROKE[name],
        "orange_fill": ORANGE_FILL[name],
        "orange_stroke": ORANGE_STROKE[name],
        "green_fill": GREEN_FILL[name],
        "green_stroke": GREEN_STROKE[name],
        "purple_fill": PURPLE_FILL[name],
        "purple_stroke": PURPLE_STROKE[name],
        "red_fill": RED_FILL[name],
        "red_stroke": RED_STROKE[name],
        "note_fill": NOTE_FILL[name],
        "note_stroke": NOTE_STROKE[name],
        "cards": CARD[name],
    }


def _text(x, y, s, theme, size=11, anchor="start", weight="400", fill=None):
    color = fill or theme["fg"]
    return (
        f'  <text x="{float(x):g}" y="{float(y):g}" font-family="{FONT}" font-size="{float(size):g}" '
        f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{s}</text>'
    )


def _block(x, y, w, h, fill, stroke, rx=4):
    return (
        f'  <rect x="{float(x):g}" y="{float(y):g}" width="{float(w):g}" height="{float(h):g}" '
        f'rx="{float(rx):g}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    )


def _card(x, y, w, h, theme, idx=0):
    fill, stroke = theme["cards"][idx % len(theme["cards"])]
    return (
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    )


def _distill_prune_svg(theme_name: str) -> str:
    t = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">蒸馏与剪枝示意（{theme_name}）</title>',
        '  <desc id="desc">左：教师软标签与温度对分布平坦度的影响、硬标签与 KD 的 toy 准确率对照；'
        "右：稀疏度与 toy 指标、非结构化与结构化剪枝、稀疏不等于加速。toy/构造示意，不是真实模型。</desc>",
        f'  <rect width="{W}" height="{H}" fill="{t["bg"]}"/>',
        _text(40, 42, "蒸馏与剪枝：软标签多带什么、稀疏付什么代价", t, 22, weight="700"),
        _text(
            40,
            68,
            "左：softmax(z/T) 的温度如何拉平分布 + 硬标签 vs KD 的 toy 准确率；右：稀疏度 vs toy 指标（剪后微调后）。toy 示意，不是真实模型。",
            t,
            11,
            fill=t["muted"],
        ),
        _card(40, 95, 540, 380, t, 0),
        _card(600, 95, 540, 380, t, 1),
    ]

    # 左栏：温度对分布平坦度
    lines.append(_text(310, 124, "左：温度 T 让软标签变平（构造概率示意）", t, 12, "middle", "700"))
    lines.append(_text(65, 152, "T=1（较尖）", t, 10, "start", "700"))
    bars_t1 = [0.62, 0.22, 0.10, 0.06]
    for i, v in enumerate(bars_t1):
        bh = v * 150
        lines.append(_block(70 + i * 44, 310 - bh, 32, bh, t["blue_fill"], t["blue_stroke"]))
        lines.append(_text(86 + i * 44, 326, f"类{i + 1}", t, 8.5, "middle", "400", t["muted"]))
        lines.append(_text(86 + i * 44, 310 - bh - 6, f"{v:.2f}", t, 8, "middle", "400", t["muted"]))
    lines.append(_text(300, 152, "T=4（更平）", t, 10, "start", "700"))
    bars_t4 = [0.36, 0.26, 0.21, 0.17]
    for i, v in enumerate(bars_t4):
        bh = v * 150
        lines.append(_block(305 + i * 44, 310 - bh, 32, bh, t["orange_fill"], t["orange_stroke"]))
        lines.append(_text(321 + i * 44, 326, f"类{i + 1}", t, 8.5, "middle", "400", t["muted"]))
        lines.append(_text(321 + i * 44, 310 - bh - 6, f"{v:.2f}", t, 8, "middle", "400", t["muted"]))
    lines.append(
        _text(65, 360, "温度 T 越大，类间相似性（暗知识）越明显；T 不是越大越好。", t, 9, "start", "400", t["muted"])
    )

    # 左栏下：硬标签 vs KD 示意条
    lines.append(_text(65, 398, "toy 学生准确率：硬标签 vs KD（数值以本机输出为准）", t, 10, "start", "700"))
    for i, (label, frac, fill, stroke) in enumerate(
        [
            ("硬标签", 0.55, t["blue_fill"], t["blue_stroke"]),
            ("KD", 0.72, t["green_fill"], t["green_stroke"]),
        ]
    ):
        y = 410 + i * 26
        lines.append(_text(65, y + 13, label, t, 9, "start", "700"))
        lines.append(_block(140, y, 380, 17, t["note_fill"], t["note_stroke"], rx=3))
        lines.append(_block(140, y, 380 * frac, 17, fill, stroke, rx=3))
        lines.append(_text(532, y + 13, "示意", t, 8.5, "end", "400", t["muted"]))

    # 右栏：稀疏度 vs toy 指标
    lines.append(_text(870, 124, "右：稀疏度与 toy 指标（剪后微调后；构造示意）", t, 12, "middle", "700"))
    # 坐标轴
    lines.append(f'  <line x1="650" y1="330" x2="1100" y2="330" stroke="{t["muted"]}" stroke-width="1"/>')
    lines.append(f'  <line x1="650" y1="160" x2="650" y2="330" stroke="{t["muted"]}" stroke-width="1"/>')
    lines.append(_text(648, 152, "toy 准确率", t, 8.5, "start", "400", t["muted"]))
    for sp, x in ((0.25, 760), (0.5, 860), (0.75, 960), (0.9, 1050)):
        lines.append(_text(x, 350, f"稀疏度 {sp:g}", t, 8.5, "middle", "400", t["muted"]))
    # 非结构化 vs 结构化 两条折线（示意，非实算）
    unstruct = [(0.25, 0.70), (0.5, 0.66), (0.75, 0.58), (0.9, 0.42)]
    struct = [(0.25, 0.69), (0.5, 0.62), (0.75, 0.46), (0.9, 0.30)]

    def _polyline(points, color, dash=""):
        coords = " ".join(f"{x},{330 - y * 170:.1f}" for sp, y in points for x in [650 + sp * 500])
        d = f' stroke-dasharray="{dash}"' if dash else ""
        return f'  <polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.5"{d}/>'

    lines.append(_polyline(unstruct, t["blue_stroke"]))
    lines.append(_polyline(struct, t["red_stroke"], "6 4"))
    for sp, y in unstruct:
        x = 650 + sp * 500
        lines.append(f'  <circle cx="{x:g}" cy="{330 - y * 170:.1f}" r="4" fill="{t["blue_stroke"]}"/>')
    for sp, y in struct:
        x = 650 + sp * 500
        lines.append(f'  <circle cx="{x:g}" cy="{330 - y * 170:.1f}" r="4" fill="{t["red_stroke"]}"/>')
    lines.append(_text(660, 180, "蓝实线：非结构化（只省存储，常不加速）", t, 8.8, "start", "400", t["blue_stroke"]))
    lines.append(
        _text(660, 198, "红虚线：结构化（整行/整头/整层，才可能省算）", t, 8.8, "start", "400", t["red_stroke"])
    )
    lines.append(
        _text(660, 380, "稀疏不等于加速：通用硬件上非结构化稀疏常常只省存储。", t, 9, "start", "400", t["muted"])
    )
    lines.append(
        _text(660, 400, "不画数字轴刻度：趋势示意，数值以本机夹具输出为准。", t, 8.8, "start", "400", t["muted"])
    )

    # 底部说明
    lines.append(
        f'  <rect x="40" y="495" width="1100" height="95" rx="10" fill="{t["note_fill"]}" '
        f'stroke="{t["note_stroke"]}" stroke-dasharray="6 4"/>'
    )
    notes = [
        "· 软标签 = 教师在各温度下的类别概率；KD 损失 = α·T²·CE(软) + (1−α)·CE(硬)",
        "· 剪后必须微调并复评；稀疏 ≠ 加速；剪枝（去连接）与量化（降位宽）不同（量化回链 C12）",
        "· toy softmax 分类器 / toy 权重，不是真实模型、不是真实精度；数值以本机输出为准",
    ]
    for i, note in enumerate(notes):
        lines.append(_text(60, 522 + i * 24, note, t, 9.2, "start", "400", t["muted"]))
    lines.append(_text(1140, 608, "toy/构造示意，不是真实模型或真机实测", t, 8.5, "end", "400", t["muted"]))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _merge_repro_svg(theme_name: str) -> str:
    t = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">模型合并与论文复现等级示意（{theme_name}）</title>',
        '  <desc id="desc">左：同源前提 → 任务向量 → soup/SLERP/TIES → 验证集选；右：复现等级阶梯'
        "（逐位/统计/趋势/仅结论对照）与证据。toy/构造记录示意，不是真实模型或真实论文复现。</desc>",
        f'  <rect width="{W}" height="{H}" fill="{t["bg"]}"/>',
        _text(40, 42, "模型合并与复现等级：同源合并有效在哪、复现到哪一级才算证据", t, 22, weight="700"),
        _text(
            40,
            68,
            "左：任务向量与 soup/SLERP/TIES 的同源合并流程；右：四个复现等级与证据要求（构造记录，不是真实论文复现）。",
            t,
            11,
            fill=t["muted"],
        ),
        _card(40, 95, 540, 400, t, 0),
        _card(600, 95, 540, 400, t, 1),
    ]

    # 左栏：合并流程（纵向步骤）
    lines.append(_text(310, 124, "左：同源合并流程（只有同基座/同架构/同 tokenizer）", t, 12, "middle", "700"))
    steps = [
        ("① 同源检查", "base_id / architecture / tokenizer 一致；不一致记 failed", t["blue_fill"], t["blue_stroke"]),
        ("② 任务向量 τ = θ_微调 − θ_基座", "只记录微调改了什么", t["blue_fill"], t["blue_stroke"]),
        (
            "③ soup / SLERP / TIES",
            "soup：权重平均；SLERP：球面插值；TIES：trim → elect sign → 合同号",
            t["green_fill"],
            t["green_stroke"],
        ),
        ("④ 验证集选模型", "测试集不参与选择；合并不能创造新能力", t["orange_fill"], t["orange_stroke"]),
    ]
    for i, (head, sub, fill, stroke) in enumerate(steps):
        y = 150 + i * 82
        lines.append(_block(70, y, 480, 56, fill, stroke, rx=8))
        lines.append(_text(90, y + 24, head, t, 10.5, "start", "700"))
        lines.append(_text(90, y + 44, sub, t, 8.8, "start", "400", t["muted"]))
        if i < len(steps) - 1:
            lines.append(
                f'  <line x1="310" y1="{y + 56}" x2="310" y2="{y + 82}" stroke="{t["muted"]}" stroke-width="1.5"/>'
            )
            lines.append(f'  <polygon points="306,{y + 76} 314,{y + 76} 310,{y + 83}" fill="{t["muted"]}"/>')
    lines.append(
        _text(
            70,
            488,
            "异源合并与置换对齐（如 Git Re-Basin）只作边界与 L3 地图，不做对齐演示。",
            t,
            8.6,
            "start",
            "400",
            t["muted"],
        )
    )

    # 右栏：复现等级阶梯
    lines.append(_text(870, 124, "右：复现等级阶梯（越往下越弱，可宣称的范围越小）", t, 12, "middle", "700"))
    levels = [
        ("逐位复现", "同环境同 seed 同结果；bitwise 对照", t["green_fill"], t["green_stroke"]),
        ("统计复现", "多 seed 分布/区间；均值在容差内", t["blue_fill"], t["blue_stroke"]),
        ("趋势复现", "方向/排序一致；可缩小模型/数据/步数", t["orange_fill"], t["orange_stroke"]),
        ("仅结论对照", "跑不了：只做纸面对照并标“未验证”", t["red_fill"], t["red_stroke"]),
    ]
    for i, (head, sub, fill, stroke) in enumerate(levels):
        y = 152 + i * 76
        width = 500 - i * 55
        x = 630 + i * 27
        lines.append(_block(x, y, width, 60, fill, stroke, rx=8))
        lines.append(_text(x + 16, y + 25, head, t, 10.5, "start", "700"))
        lines.append(_text(x + 16, y + 45, sub, t, 8.8, "start", "400", t["muted"]))
    lines.append(
        _text(
            630,
            480,
            "复现清单七项：代码 commit、数据版本、模型卡、关键超参与 seed、环境、命令、结果位置。",
            t,
            8.6,
            "start",
            "400",
            t["muted"],
        )
    )
    lines.append(
        _text(
            630,
            498,
            "复现演示全部用 repro 的构造夹具记录；不指定论文、不写原文数值、不写“复现成功”。",
            t,
            8.6,
            "start",
            "400",
            t["muted"],
        )
    )

    # 底部说明
    lines.append(
        f'  <rect x="40" y="515" width="1100" height="76" rx="10" fill="{t["note_fill"]}" '
        f'stroke="{t["note_stroke"]}" stroke-dasharray="6 4"/>'
    )
    notes = [
        "· 合并边界：不创造新能力、不替代蒸馏/多任务训练；验证集选模型避免测试集泄漏",
        "· 趋势复现 ≠ 完全复现；单 seed 不宣称统计复现；数据/污染/泄漏与多 seed 不可省",
    ]
    for i, note in enumerate(notes):
        lines.append(_text(60, 541 + i * 22, note, t, 9.4, "start", "400", t["muted"]))
    lines.append(_text(1140, 608, "toy/构造记录示意，不是真实模型或真实论文复现", t, 8.5, "end", "400", t["muted"]))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def output_dir() -> Path:
    here = Path(__file__).resolve()
    # code/shiguang/track-c/c13/make_figures.py -> book/track-c/assets/images/c13
    return here.parents[4] / "book" / "track-c" / "assets" / "images" / "c13"


def main(out: str | None = None) -> list[Path]:
    target = Path(out) if out else output_dir()
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for theme_name, filename, renderer in (
        ("light", "fig-c13-1-distill-prune-light.svg", _distill_prune_svg),
        ("dark", "fig-c13-1-distill-prune-dark.svg", _distill_prune_svg),
        ("light", "fig-c13-2-merge-repro-light.svg", _merge_repro_svg),
        ("dark", "fig-c13-2-merge-repro-dark.svg", _merge_repro_svg),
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
