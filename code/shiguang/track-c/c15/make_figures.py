"""C15 写图工具：纯 Python 字符串模板生成 2 对浅/深 SVG（不依赖 matplotlib）。

- fig-c15-1-evidence-to-bullet：上一章交 C15 接口 → 简历项目条目（六要素/四件套）
  → STAR 讲述（S/T/A/R）→ 常见追问（九类）→ 结论/证据/限定；侧边列 C 侧工件。
- fig-c15-2-star-followup-decision：条目/STAR/追问的证据对齐判断图（纵向分支）。
全部是构造示例示意，不是招聘标准、真实简历/招聘材料或就业结论。
"""

from __future__ import annotations

from pathlib import Path

W = 1180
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


def _text(x, y, s, t, size=11, anchor="start", weight="400", fill=None):
    color = fill or t["fg"]
    return (
        f'  <text x="{float(x):g}" y="{float(y):g}" font-family="{FONT}" font-size="{float(size):g}" '
        f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{s}</text>'
    )


def _block(x, y, w, h, fill, stroke, rx=4):
    return (
        f'  <rect x="{float(x):g}" y="{float(y):g}" width="{float(w):g}" height="{float(h):g}" '
        f'rx="{float(rx):g}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    )


def _card(x, y, w, h, t, idx=0):
    fill, stroke = t["cards"][idx % len(t["cards"])]
    return (
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    )


def _arrow(x1, y1, x2, y2, color):
    return (
        f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.8"/>'
        f'  <polygon points="{x2 - 6},{y2 - 5} {x2 + 2},{y2} {x2 - 6},{y2 + 5}" fill="{color}"/>'
    )


def _evidence_to_bullet_svg(theme_name: str) -> str:
    t = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="640" viewBox="0 0 1180 640" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">从证据到简历条目、STAR 与常见追问示意（{theme_name}）</title>',
        '  <desc id="desc">横向链路：上一章交 C15 接口 → 简历项目条目（六要素与量化四件套）'
        "→ STAR 讲述（S/T/A/R）→ 常见追问（九类）→ 结论/证据/限定；侧边列 C 侧工件。构造示例，不是招聘结论。</desc>",
        f'  <rect width="{W}" height="640" fill="{t["bg"]}"/>',
        _text(40, 42, "从证据到简历条目、STAR 与常见追问：每个数字都回到工件", t, 22, weight="700"),
        _text(
            40,
            68,
            "上一章交 C15 接口先压成条目与四件套，再讲成 STAR，最后用九类追问对齐证据。构造示例，不是招聘标准或就业结论。",
            t,
            11,
            fill=t["muted"],
        ),
    ]
    # 顶部五步横向链
    steps = [
        ("① 上一章交 C15 接口", "结论 + 工件 + 字段位置\n+ 限定与能说/不能说"),
        ("② 简历项目条目", "六要素 + 四件套\n基线 / 口径 / 时间窗 / 证据"),
        ("③ STAR 讲述", "S 问题与约束 · T 目标\nA 取舍与动作 · R 结果与边界"),
        ("④ 常见追问（九类）", "数据/基线/指标/离线线上\n复现/成本/上线/合规/限制"),
        ("⑤ 结论 / 证据 / 限定", "先结论，再证据位置\n答不上标未验证并写补证"),
    ]
    x = 40
    colors = [t["blue_fill"], t["blue_fill"], t["orange_fill"], t["orange_fill"], t["green_fill"]]
    strokes = [t["blue_stroke"], t["blue_stroke"], t["orange_stroke"], t["orange_stroke"], t["green_stroke"]]
    for i, (head, sub) in enumerate(steps):
        lines.append(_block(x, 95, 200, 78, colors[i], strokes[i], rx=8))
        lines.append(_text(x + 14, 124, head, t, 11.5, "start", "700"))
        for j, part in enumerate(sub.split("\n")):
            lines.append(_text(x + 14, 144 + j * 15, part, t, 8.8, "start", "400", t["muted"]))
        if i < len(steps) - 1:
            lines.append(_arrow(x + 200, 134, x + 224, 134, t["muted"]))
        x += 225

    # 左：条目六要素与四件套
    lines.append(_card(40, 195, 540, 360, t, 0))
    lines.append(_text(310, 224, "简历项目条目：六要素与量化四件套", t, 12, "middle", "700"))
    rows = [
        ("项目定位", "一句话说清任务与业务对象"),
        ("场景与约束", "数据条件、设备与算力前提、时间窗"),
        ("角色与范围", "独立完成 / 在已有基线上完成 / 复现"),
        ("动作", "方法、取舍、工程步骤；写清放弃了什么"),
        ("可核对结果", "基线 + 口径版本 + 时间窗 + 限定"),
        ("证据入口", "四入口路径 + 工件#字段位置"),
    ]
    y = 246
    for head, sub in rows:
        lines.append(_block(65, y, 110, 38, t["blue_fill"], t["blue_stroke"], rx=6))
        lines.append(_text(120, y + 24, head, t, 9.6, "middle", "700"))
        lines.append(_text(190, y + 24, sub, t, 9.4, "start", "400"))
        y += 48
    lines.append(
        _text(
            65,
            540,
            "区间/样本量只在有评测协议时补；不因缺区间判失败；无数字与负结果照实写。",
            t,
            8.8,
            "start",
            "400",
            t["muted"],
        )
    )

    # 右：C 侧工件
    lines.append(_card(600, 195, 540, 360, t, 1))
    lines.append(_text(870, 224, "C 侧工件（证据位置类别，按名称回链）", t, 12, "middle", "700"))
    ev = [
        ("checkpoint 与版本指针", "训练配置与 seed：回链微调对齐实验与复现记录"),
        ("推理 benchmark 记录", "P50/P95/P99、TTFT、TPOT、吞吐与失败率的位置"),
        ("复现记录与复现等级", "逐位 / 统计 / 趋势 / 仅结论对照：只作口径与限定"),
        ("模型卡与对齐安全评测", "版本指针、拒答率等记录位置；只按名称回链"),
        ("合规台账与成本基线", "只写流程与检查项，不构成法律意见；不算实测报价"),
    ]
    y = 250
    for head, sub in ev:
        lines.append(_block(625, y, 490, 46, t["note_fill"], t["note_stroke"], rx=6))
        lines.append(_text(640, y + 19, head, t, 10, "start", "700"))
        lines.append(_text(640, y + 37, sub, t, 8.8, "start", "400", t["muted"]))
        y += 54
    lines.append(
        _text(
            625,
            530,
            "status：ok → 退 0；ok_with_skip / fail → 退 1；输入/规则文件错误 → 退 2。",
            t,
            8.8,
            "start",
            "400",
            t["muted"],
        )
    )

    lines.append(
        f'  <rect x="40" y="570" width="1100" height="46" rx="10" fill="{t["note_fill"]}" '
        f'stroke="{t["note_stroke"]}" stroke-dasharray="6 4"/>'
    )
    lines.append(
        _text(
            60,
            598,
            "构造示例，不是真实简历或招聘材料；不上线不写“上线系统”，无基线不写百分比，单 seed 不写“稳定提升”。",
            t,
            9,
            "start",
            "400",
            t["muted"],
        )
    )
    lines.append(_text(1140, 630, "构造夹具/构造示例，不是真实招聘结论或就业承诺", t, 8.5, "end", "400", t["muted"]))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _star_followup_decision_svg(theme_name: str) -> str:
    t = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="720" viewBox="0 0 1180 720" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">条目、STAR 与追问的证据对齐判断图（{theme_name}）</title>',
        '  <desc id="desc">纵向判断：一条简历条目、一段 STAR 或一个追问依次检查四件套、角色边界、'
        "工件与字段、未验证处理与两版一致；任何一项不过就删数字、改定性或改角色叙述；"
        "通过后落到结论、证据、限定与面试表达边界。</desc>",
        f'  <rect width="{W}" height="720" fill="{t["bg"]}"/>',
        _text(40, 42, "条目、STAR 与追问：五关判断，过了才写进简历与讲述", t, 22, weight="700"),
        _text(
            40,
            68,
            "每一项不过就删数字、改定性、改角色叙述或标未验证；全过才落到结论、证据、限定。构造示例，不是招聘结论。",
            t,
            11,
            fill=t["muted"],
        ),
    ]
    steps = [
        ("起点", "一条简历条目 / 一段 STAR 讲述 / 一个追问", t["blue_fill"], t["blue_stroke"]),
        (
            "第 1 关：每个数字有基线、口径版本、时间窗吗？",
            "否 → 删数字改定性，或补证据；缺一项不写百分比",
            t["blue_fill"],
            t["blue_stroke"],
        ),
        (
            "第 2 关：角色与边界写清了吗？",
            "否 → 改角色叙述：独立完成 / 在已有基线上完成 / 复现",
            t["green_fill"],
            t["green_stroke"],
        ),
        (
            "第 3 关：每段能指到工件与字段位置吗？",
            "否 → 降级（部分能说）或标“未验证”，写 unverified_note",
            t["green_fill"],
            t["green_stroke"],
        ),
        (
            "第 4 关：追问答不上时标“未验证”并写补证方式了吗？",
            "否 → 补 unverified_note；不编、不绕、不冒认上线",
            t["orange_fill"],
            t["orange_stroke"],
        ),
        (
            "第 5 关：1 分钟版与完整版结论一致吗？",
            "否 → 以证据链为准改回；两版只压缩，不改变结论",
            t["orange_fill"],
            t["orange_stroke"],
        ),
        (
            "通过 → 结论 / 证据 / 限定",
            "进入面试表达：本方向八股与业务场景归下一章；题单归 E5",
            t["purple_fill"],
            t["purple_stroke"],
        ),
    ]
    y = 100
    for i, (head, sub, fill, stroke) in enumerate(steps):
        lines.append(_block(40, y, 700, 66, fill, stroke, rx=10))
        lines.append(_text(60, y + 27, head, t, 11.5, "start", "700"))
        lines.append(_text(60, y + 49, sub, t, 9.2, "start", "400", t["muted"]))
        if i < len(steps) - 1:
            lines.append(f'  <polygon points="{390},{y + 66} {397},{y + 66} {393.5},{y + 73}" fill="{t["muted"]}"/>')
        y += 78

    # 右侧：处置与反例
    lines.append(_card(770, 100, 370, 450, t, 0))
    lines.append(_text(955, 128, "常见不过关与处置", t, 12, "middle", "700"))
    bads = [
        ("“提升 30%” 无基线", "改定性或补基线/口径/时间窗"),
        ("“已上线、稳定提升”", "改“本地离线原型，未上线”"),
        ("“负责整个项目”", "改角色边界：独立完成 / 在已有基线上完成"),
        ("“换 seed 一定成立”", "标“未验证”，写多 seed 补证方式"),
        ("“完全复现”", "改“仅趋势等级方向一致”"),
        ("答不上追问却硬答", "标“未验证”，写补证方式"),
    ]
    yy = 152
    for left, right in bads:
        lines.append(_block(790, yy, 330, 58, t["red_fill"], t["red_stroke"], rx=6))
        lines.append(_text(804, yy + 22, left, t, 9.6, "start", "700"))
        lines.append(_text(804, yy + 42, right, t, 8.8, "start", "400", t["muted"]))
        yy += 66

    lines.append(
        f'  <rect x="40" y="660" width="1100" height="42" rx="10" fill="{t["note_fill"]}" '
        f'stroke="{t["note_stroke"]}" stroke-dasharray="6 4"/>'
    )
    lines.append(
        _text(
            60,
            686,
            "构造示例，不是招聘标准或就业结论；真实投递、面试与 ATS 只入 L3 地图并逐行“未验证”；本轮不写就业承诺。",
            t,
            9,
            "start",
            "400",
            t["muted"],
        )
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


FIGURES = {
    "fig-c15-1-evidence-to-bullet": _evidence_to_bullet_svg,
    "fig-c15-2-star-followup-decision": _star_followup_decision_svg,
}


def main(out: str | None = None) -> list[Path]:
    base = Path(out) if out else Path(__file__).resolve().parents[4] / "book" / "track-c" / "assets" / "images" / "c15"
    base.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for stem, fn in FIGURES.items():
        for theme in ("light", "dark"):
            path = base / f"{stem}-{theme}.svg"
            path.write_text(fn(theme), encoding="utf-8")
            paths.append(path)
    return paths


if __name__ == "__main__":
    for p in main():
        print(p)
