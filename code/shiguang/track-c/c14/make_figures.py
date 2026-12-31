"""C14 写图工具：纯 Python 字符串模板生成 2 对浅/深 SVG（不依赖 matplotlib）。

- fig-c14-1-launch-retro：上线清单（六类）→ 上线记录与反馈 → 上线复盘 → 行动项闭环；侧边标模型/实验特有证据。
- fig-c14-2-evidence-portfolio：左：证据链（结论→工件→字段位置→限定）与能说/不能说/未验证；
  右：作品集四入口与六段项目故事。
全部是构造示例示意，不是真实上线结论、真实项目或招聘结论，不构成法律意见。
"""

from __future__ import annotations

from pathlib import Path

W = 1180
H = 640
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
    return f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.8"/>'


def _launch_retro_svg(theme_name: str) -> str:
    t = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">上线清单与上线复盘闭环示意（{theme_name}）</title>',
        '  <desc id="desc">横向链路：上线清单六类接口行 → 上线记录与反馈 → 上线复盘（结论/限制/下一步）'
        "→ 行动项闭环；侧边标模型/实验特有证据。构造示例，不是真实上线。</desc>",
        f'  <rect width="{W}" height="{H}" fill="{t["bg"]}"/>',
        _text(40, 42, "上线清单与上线复盘：先能检查，再谈复盘闭环", t, 22, weight="700"),
        _text(
            40,
            68,
            "六类接口行逐项核对证据与状态，再看复盘与行动项闭环。构造示例，不是真实上线记录或平台流程。",
            t,
            11,
            fill=t["muted"],
        ),
    ]
    # 顶部横向链
    steps = [
        ("① 上线清单", "数据 / 评测 / 发布门 /\n降级与回滚 / 监控 / 合规", t["blue_fill"], t["blue_stroke"]),
        (
            "② 上线记录与反馈",
            "版本、checkpoint、config、seed\n时间窗、观察与反馈来源",
            t["blue_fill"],
            t["blue_stroke"],
        ),
        ("③ 上线复盘", "结论 / 限制 / 下一步\n无责；区别于事故复盘", t["orange_fill"], t["orange_stroke"]),
        ("④ 行动项闭环", "owner / 期限 / 验证 / 状态\nclosed 须有验证", t["green_fill"], t["green_stroke"]),
    ]
    x = 40
    for i, (head, sub, fill, stroke) in enumerate(steps):
        lines.append(_block(x, 95, 250, 74, fill, stroke, rx=8))
        lines.append(_text(x + 16, 126, head, t, 12.5, "start", "700"))
        parts = sub.split("\n")
        for j, part in enumerate(parts):
            lines.append(_text(x + 16, 147 + j * 16, part, t, 9.2, "start", "400", t["muted"]))
        if i < len(steps) - 1:
            lines.append(_arrow(x + 250, 132, x + 280, 132, t["muted"]))
            lines.append(f'  <polygon points="{x + 274},127 {x + 282},132 {x + 274},137" fill="{t["muted"]}"/>')
        x += 290

    # 左栏：六类接口行
    lines.append(_card(40, 195, 540, 360, t, 0))
    lines.append(_text(310, 224, "上线清单六类接口行与证据（按名称回链）", t, 12, "middle", "700"))
    rows = [
        ("数据", "数据卡、切片清单、切分与版本指针", "done 需 工件#字段位置"),
        ("评测", "评测协议、主指标/护栏、回归门、复现记录", "done 需 工件#字段位置"),
        ("发布门", "工程门：lint/格式/测试/编译/发布清单", "done 需 工件#字段位置"),
        ("降级与回滚", "上一版 checkpoint、回滚清单、降级阶梯", "done / na 写原因"),
        ("监控", "日志/Trace/SLO、模型卡与版本指针", "done 需 工件#字段位置"),
        ("合规", "许可台账、标识/披露、风险清单、复核台账", "只写流程与检查项"),
    ]
    y = 248
    for cat, what, rule in rows:
        lines.append(_block(65, y, 105, 30, t["blue_fill"], t["blue_stroke"], rx=6))
        lines.append(_text(117, y + 20, cat, t, 10, "middle", "700"))
        lines.append(_text(180, y + 13, what, t, 9.6, "start", "700"))
        lines.append(_text(180, y + 27, rule, t, 8.8, "start", "400", t["muted"]))
        lines.append(_text(555, y + 20, "LR", t, 8.6, "end", "400", t["muted"]))
        y += 42
    lines.append(
        _text(65, 512, "pending 不算通过；done 无证据不算通过；na 需原因且记 skip。", t, 9, "start", "400", t["muted"])
    )
    lines.append(
        _text(65, 532, "合规台账只写流程与检查项；涉及规则判断标注不构成法律意见。", t, 9, "start", "400", t["muted"])
    )

    # 右栏：模型/实验特有证据 + 状态与退出码
    lines.append(_card(600, 195, 540, 360, t, 1))
    lines.append(_text(870, 224, "模型/实验特有证据与检查结果口径", t, 12, "middle", "700"))
    ev = [
        ("checkpoint 与版本", "目标 ckpt、上一版 ckpt、model_version 必填；回滚目标在复盘阶段校验"),
        ("训练配置与 seed", "config_id、seed 写入 release 块；缺项或非整数记 fail"),
        ("benchmark", "P50/P95/P99、TTFT、TPOT、吞吐、失败/超时率的记录位置"),
        ("复现记录", "reproduction_level/status；只作记录校验，不是论文复现结论"),
        ("模型卡与对齐安全评测", "版本指针、拒答率等记录位置；只按名称回链"),
    ]
    y = 250
    for head, sub in ev:
        lines.append(_block(625, y, 490, 44, t["note_fill"], t["note_stroke"], rx=6))
        lines.append(_text(640, y + 18, head, t, 10, "start", "700"))
        lines.append(_text(640, y + 35, sub, t, 8.8, "start", "400", t["muted"]))
        y += 52
    lines.append(
        _text(
            625,
            520,
            "status：ok → 退 0；ok_with_skip / fail → 退 1；输入/规则文件错误 → 退 2。",
            t,
            9,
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
            "构造示例，不是真实上线记录；项目类别按名称点名（P5-C 继续预训练与推理 benchmark、P6 毕业项目），不附读数、不写已上线、不写就业承诺。",
            t,
            9,
            "start",
            "400",
            t["muted"],
        )
    )
    lines.append(_text(1140, 630, "构造夹具/构造示例，不是真实上线或招聘结论", t, 8.5, "end", "400", t["muted"]))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _evidence_portfolio_svg(theme_name: str) -> str:
    t = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">证据链与作品集四入口示意（{theme_name}）</title>',
        '  <desc id="desc">左：结论 → 工件 → 字段位置 → 限定，与能说/不能说/未验证三栏；'
        "右：作品集四入口与六段项目故事。构造示例，不是招聘标准。</desc>",
        f'  <rect width="{W}" height="{H}" fill="{t["bg"]}"/>',
        _text(40, 42, "证据链与作品集：每条结论能追到工件，故事经得起追问", t, 22, weight="700"),
        _text(
            40,
            68,
            "左：结论→工件→字段位置→限定，分成能说/不能说/未验证；右：四入口与六段项目故事。构造示例，不是招聘结论。",
            t,
            11,
            fill=t["muted"],
        ),
        _card(40, 95, 540, 430, t, 0),
        _card(600, 95, 540, 430, t, 1),
    ]

    # 左：证据链纵向
    lines.append(_text(310, 124, "左：证据链与三栏结论边界", t, 12, "middle", "700"))
    chain = [
        ("结论 Claim", "能被一句话复述的判断，标结论强度等级（回链基础册第 58 章）", t["blue_fill"], t["blue_stroke"]),
        (
            "工件 Artifact",
            "数据卡、模型卡、训练日志、评测/benchmark、复现记录、上线清单、台账",
            t["blue_fill"],
            t["blue_stroke"],
        ),
        ("字段位置 Locator", "写入 evidence：工件#字段位置，多个用分号或逗号分隔", t["green_fill"], t["green_stroke"]),
        (
            "限定 Limitation",
            "基线、样本量/区间、时间窗、口径版本、seed 数、构造/toy 标注",
            t["orange_fill"],
            t["orange_stroke"],
        ),
    ]
    y = 148
    for head, sub, fill, stroke in chain:
        lines.append(_block(65, y, 490, 52, fill, stroke, rx=8))
        lines.append(_text(82, y + 21, head, t, 10.5, "start", "700"))
        lines.append(_text(82, y + 39, sub, t, 8.6, "start", "400", t["muted"]))
        if head != chain[-1][0]:
            lines.append(f'  <polygon points="305,{y + 52} 312,{y + 52} 308.5,{y + 59}" fill="{t["muted"]}"/>')
        y += 62

    lines.append(_text(65, 424, "三栏边界", t, 10.5, "start", "700"))
    cols = [
        ("能说", "有工件与限定支撑", t["green_fill"], t["green_stroke"]),
        ("不能说", "工件不支持或相反", t["red_fill"], t["red_stroke"]),
        ("未验证", "没跑 / 没测 / 没上线", t["orange_fill"], t["orange_stroke"]),
    ]
    x = 65
    for head, sub, fill, stroke in cols:
        lines.append(_block(x, 438, 155, 58, fill, stroke, rx=8))
        lines.append(_text(x + 12, 462, head, t, 10.5, "start", "700"))
        lines.append(_text(x + 12, 481, sub, t, 8.6, "start", "400", t["muted"]))
        x += 165
    lines.append(
        _text(
            65,
            514,
            "缺环就降级：把过度声称改成带限定的诚实表述；未验证写 unverified_note。",
            t,
            8.8,
            "start",
            "400",
            t["muted"],
        )
    )

    # 右：四入口 + 六段故事
    lines.append(_text(870, 124, "右：作品集四入口与六段项目故事", t, 12, "middle", "700"))
    slots = [
        ("仓库 repo", "README 能跑；写本地可运行步骤"),
        ("报告 report", "结论 + 限制 + 未验证项"),
        ("文章 article", "取舍与复盘，不写成绩总结"),
        ("演示 demo", "本地可运行步骤或说明；在线演示归 L3"),
    ]
    y = 148
    for head, sub in slots:
        lines.append(_block(625, y, 230, 48, t["purple_fill"], t["purple_stroke"], rx=8))
        lines.append(_text(640, y + 20, head, t, 10, "start", "700"))
        lines.append(_text(640, y + 37, sub, t, 8.4, "start", "400", t["muted"]))
        y += 56
    lines.append(_text(875, 420, "六段项目故事（每段能指到工件）", t, 10.5, "start", "700"))
    story = ["问题与约束", "数据与基线", "方案与取舍", "结果与区间", "上线与复盘", "边界与未验证"]
    for i, seg in enumerate(story):
        col = i % 3
        row = i // 3
        x = 875 + col * 87
        yy = 432 + row * 38
        lines.append(_block(x, yy, 80, 30, t["orange_fill"], t["orange_stroke"], rx=6))
        lines.append(_text(x + 40, yy + 20, seg, t, 8.2, "middle", "400"))
    lines.append(
        _text(
            865,
            514,
            "3 分钟版讲证据，1 分钟版保留取舍与边界，两版共用同一份证据清单。",
            t,
            8.8,
            "start",
            "400",
            t["muted"],
        )
    )

    lines.append(
        f'  <rect x="40" y="550" width="1100" height="62" rx="10" fill="{t["note_fill"]}" '
        f'stroke="{t["note_stroke"]}" stroke-dasharray="6 4"/>'
    )
    lines.append(
        _text(
            60,
            575,
            "· 简历量化写法、STAR 与常见追问归下一章《简历与项目讲述》；本方向八股与业务场景归再下一章",
            t,
            9,
            "start",
            "400",
            t["muted"],
        )
    )
    lines.append(
        _text(
            60,
            597,
            "· 构造示例，不是真实项目或招聘标准；项目点名不附读数、不写已上线、不写就业承诺；真实平台未验证",
            t,
            9,
            "start",
            "400",
            t["muted"],
        )
    )
    lines.append(_text(1140, 630, "构造夹具/构造示例，不是招聘结论或就业承诺", t, 8.5, "end", "400", t["muted"]))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


FIGURES = {
    "fig-c14-1-launch-retro": _launch_retro_svg,
    "fig-c14-2-evidence-portfolio": _evidence_portfolio_svg,
}


def main(out: str | None = None) -> list[Path]:
    base = Path(out) if out else Path(__file__).resolve().parents[4] / "book" / "track-c" / "assets" / "images" / "c14"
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
