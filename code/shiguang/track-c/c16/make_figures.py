"""C16 写图工具：纯 Python 字符串模板生成 2 对浅/深 SVG（不依赖 matplotlib）。

- fig-c16-1-question-to-answer：三类问题（核心概念追问五段、业务场景题七步、领域题与
  项目混合追问四步对齐）→ 证据与口径对齐 → 口述与自评；侧边列 C 侧工件；构造示例。
- fig-c16-2-scenario-steps：业务场景题七步（纵向）+ 答不上来分支；右侧列六类场景与回链 C 章。
全部是构造示例示意，不是面试评分标准、真实面试或就业结论。
"""

from __future__ import annotations

from pathlib import Path

FONT = "Noto Sans SC, Source Han Sans SC, Microsoft YaHei, sans-serif"

THEMES = {
    "light": {
        "bg": "#ffffff",
        "fg": "#1f2933",
        "muted": "#52606d",
        "blue": "#dbeafe",
        "blue_s": "#2f6f9f",
        "orange": "#ffe8cc",
        "orange_s": "#b45309",
        "green": "#dcfce7",
        "green_s": "#2f7d4f",
        "purple": "#ede9fe",
        "purple_s": "#6d28d9",
        "red": "#fecaca",
        "red_s": "#b91c1c",
        "note": "#f8fafc",
        "note_s": "#94a3b8",
        "card_a": "#eef6ff",
        "card_a_s": "#2f6f9f",
        "card_b": "#fdf2f8",
        "card_b_s": "#9d174d",
    },
    "dark": {
        "bg": "#0f172a",
        "fg": "#e2e8f0",
        "muted": "#cbd5e1",
        "blue": "#1e3a5f",
        "blue_s": "#7dd3fc",
        "orange": "#5a3410",
        "orange_s": "#fdba74",
        "green": "#14532d",
        "green_s": "#86efac",
        "purple": "#312e81",
        "purple_s": "#c4b5fd",
        "red": "#5b1a1a",
        "red_s": "#fca5a5",
        "note": "#111a2e",
        "note_s": "#64748b",
        "card_a": "#1e293b",
        "card_a_s": "#94a3b8",
        "card_b": "#1e293b",
        "card_b_s": "#94a3b8",
    },
}


def _t(x: float, y: float, s: str, size: float, fill: str, anchor: str = "start", weight: str = "400") -> str:
    return (
        f'  <text x="{x:g}" y="{y:g}" font-family="{FONT}" font-size="{size:g}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'
    )


def _r(x: float, y: float, w: float, h: float, fill: str, stroke: str, rx: int = 8) -> str:
    return (
        f'  <rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    )


def _arrow(x1: float, y: float, x2: float, stroke: str) -> str:
    return (
        f'  <line x1="{x1:g}" y1="{y:g}" x2="{x2:g}" y2="{y:g}" stroke="{stroke}" stroke-width="1.8"/>'
        f'  <polygon points="{x2 - 6:g},{y - 5:g} {x2 + 2:g},{y:g} {x2 - 6:g},{y + 5:g}" fill="{stroke}"/>'
    )


def _fig1(theme_name: str) -> str:
    c = THEMES[theme_name]
    out = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="580" viewBox="0 0 1180 580" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">从问题到回答：三类问题与证据对齐示意（{theme_name}）</title>',
        '  <desc id="desc">横向流程：核心概念追问五段、业务场景题七步、领域题与项目混合追问四步对齐 → '
        "证据与口径对齐 → 口述与自评；构造示例，不是面试结论。</desc>",
        f'  <rect width="1180" height="580" fill="{c["bg"]}"/>',
        _t(40, 42, "从问题到回答：三类问题 → 证据与口径对齐 → 口述与自评", 22, c["fg"], weight="700"),
        _t(
            40,
            68,
            "核心概念追问用五段，业务场景题按七步，领域题与项目混合追问按四步对齐；答不上标未验证并写补证。构造示例，不是面试标准。",
            11,
            c["muted"],
        ),
    ]
    steps = [
        ("① 核心概念追问", "结论 → 机制与最小例子|→ 落点 → 常见坑 → 边界", "blue"),
        ("② 业务场景题", "七步：澄清目标与算力|→ 口径 → 数据 → 基线 → 评估", "blue"),
        ("③ 领域题与项目追问", "结论 → 机制/口径 → 证据或回链|→ 限定/未验证", "orange"),
        ("④ 证据与口径对齐", "工件 + 字段位置；口径版本|能说 / 不能说 / 未验证", "orange"),
        ("⑤ 口述与自评", "先结论再机制再边界|答不上标未验证并写补证", "green"),
    ]
    x = 40.0
    for i, (head, sub, key) in enumerate(steps):
        out.append(_r(x, 95, 200, 84, c[key], c[f"{key}_s"], rx=8))
        out.append(_t(x + 14, 122, head, 11.2, c["fg"], weight="700"))
        for j, part in enumerate(sub.split("|")):
            out.append(_t(x + 14, 143 + j * 15, part, 8.5, c["muted"]))
        if i < len(steps) - 1:
            out.append(_arrow(x + 200, 136, x + 224, c["muted"]))
        x += 225

    out.append(_r(40, 200, 540, 310, c["card_a"], c["card_a_s"], rx=10))
    out.append(_t(310, 228, "五段结构与七类问题域", 12, c["fg"], "middle", "700"))
    rows = [
        ("一句话结论", "先给定义或判断，防铺垫太长"),
        ("机制与最小例子", "讲够用的公式或最小例子，防不说为什么"),
        ("业务落点", "落回链路、指标与回链章，防没有业务"),
        ("常见坑", "一个反例或误解，防只讲对不讲错"),
        ("边界与未验证", "不成立条件与下一步，防把话说满"),
    ]
    y = 248
    for head, sub in rows:
        out.append(_r(65, y, 130, 38, c["blue"], c["blue_s"], rx=6))
        out.append(_t(130, y + 24, head, 9.2, c["fg"], "middle", "700"))
        out.append(_t(205, y + 24, sub, 8.9, c["fg"]))
        y += 48
    out.append(
        _t(
            65,
            500,
            "七类问题域：预训练与配比、分布式与显存、微调与对齐、推理与量化、蒸馏与复现、评测与 benchmark、部署监控与合规。",
            8.4,
            c["muted"],
        )
    )

    out.append(_r(600, 200, 540, 310, c["card_b"], c["card_b_s"], rx=10))
    out.append(_t(870, 228, "C 侧工件（证据类别，按名称回链 C 章）", 12, c["fg"], "middle", "700"))
    ev = [
        ("显存与并行账、训练配置与 seed", "回链分布式训练基础、分布式训练进阶"),
        ("配比/继续预训练方案、对齐实验设计", "回链数据配比、微调与对齐实验"),
        ("Reward Hacking 与长度偏差审计", "奖励与人工评估双轨、奖励与长度相关性"),
        ("benchmark 协议与推理指标", "P50/P95、TTFT、TPOT、吞吐与并发"),
        ("复现记录与等级、模型卡、合规台账", "只写流程与检查项，不构成法律意见"),
    ]
    y = 254
    for head, sub in ev:
        out.append(_r(625, y, 490, 44, c["note"], c["note_s"], rx=6))
        out.append(_t(640, y + 18, head, 9.8, c["fg"], weight="700"))
        out.append(_t(640, y + 35, sub, 8.5, c["muted"]))
        y += 52

    out.append(_r(40, 520, 1100, 40, c["note"], c["note_s"], rx=10))
    out.append(
        _t(
            60,
            546,
            "构造示例，不是真实面试或招聘材料；不背公司面经、不押题、不编数字；构造示例不当真实读数，E5 是题单与系统设计唯一来源。",
            9,
            c["muted"],
        )
    )
    out.append(_t(1140, 572, "构造夹具/构造示例，不是真实面试结论或就业承诺", 8.5, c["muted"], "end"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _fig2(theme_name: str) -> str:
    c = THEMES[theme_name]
    out = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="690" viewBox="0 0 1180 690" '
        'role="img" aria-labelledby="title desc">',
        f'  <title id="title">业务场景题七步与答不上来分支（{theme_name}）</title>',
        '  <desc id="desc">纵向七步：澄清目标约束与算力前提 → 主指标护栏与口径 → 数据切分与评测集 → '
        "方案与基线 → 评估与复现 → 上线监控与回滚 → 风险合规与边界；答不上来分支为标未验证并写补证；"
        "右侧列六类场景与回链 C 章。</desc>",
        f'  <rect width="1180" height="690" fill="{c["bg"]}"/>',
        _t(40, 42, "业务场景题：先把目标、约束与算力问清，再谈方案与指标", 22, c["fg"], weight="700"),
        _t(
            40,
            68,
            "七步各给输出；答不上来标未验证并写补证，记入待补清单。构造示例，不是面试标准或公司流程。",
            11,
            c["muted"],
        ),
    ]
    steps = [
        ("第 1 步：澄清目标、约束与算力前提", "输出：目标、成功标准、显存/延迟/合规约束；漏项：不问算力", "blue"),
        ("第 2 步：主指标 / 护栏 / 口径版本", "输出：口径卡与护栏；漏项：只报单一分数", "blue"),
        ("第 3 步：数据、切分、泄漏与评测集", "输出：切分与污染检查；漏项：测试集参与训练", "green"),
        ("第 4 步：方案与基线（含降级路线）", "输出：基线、取舍与降级阶梯；漏项：无基线", "green"),
        ("第 5 步：评估与实验 / 复现", "输出：评测协议、复现等级与 seed；漏项：把趋势当逐位", "orange"),
        ("第 6 步：上线、监控与回滚", "输出：发布门、回滚条件与监控；漏项：只在本地写“上线”", "orange"),
        ("第 7 步：风险、合规与边界", "输出：风险清单与未验证项；漏项：自检说“肯定合规”", "purple"),
    ]
    y = 95.0
    for i, (head, sub, key) in enumerate(steps):
        out.append(_r(40, y, 700, 60, c[key], c[f"{key}_s"], rx=10))
        out.append(_t(60, y + 24, head, 11.2, c["fg"], weight="700"))
        out.append(_t(60, y + 44, sub, 8.9, c["muted"]))
        if i < len(steps) - 1:
            out.append(f'  <polygon points="390,{y + 60:g} 397,{y + 60:g} 393.5,{y + 67:g}" fill="{c["muted"]}"/>')
        y += 72

    out.append(_r(40, 600, 700, 40, c["red"], c["red_s"], rx=8))
    out.append(
        _t(
            60,
            626,
            "分支：任何一步答不上来 → 标“未验证” + 写补证方式 → 记入待补清单（不硬编、不沉默）",
            9.6,
            c["fg"],
            weight="700",
        )
    )

    out.append(_r(770, 95, 370, 470, c["card_a"], c["card_a_s"], rx=10))
    out.append(_t(955, 123, "六类场景：先查什么、回链 C 章", 12, c["fg"], "middle", "700"))
    scenes = [
        ("训练异常 / OOM", "先查模型状态是否放得下；回链分布式训练基础"),
        ("对齐退化", "先查奖励与人工评估背离、长度偏差；回链微调与对齐"),
        ("推理指标变差", "先查协议与尾延迟、批处理与量化；回链推理引擎与量化"),
        ("复现不一致", "先查环境、seed、切分与等级；回链蒸馏与复现"),
        ("数据污染与泄漏", "先查切分、去重与来源隔离；回链评测体系与数据工程"),
        ("算力预算", "先查显存、步数与降级阶梯；回链附录五与微调与对齐"),
    ]
    yy = 145.0
    for head, sub in scenes:
        out.append(_r(790, yy, 330, 54, c["note"], c["note_s"], rx=6))
        out.append(_t(804, yy + 20, head, 9.6, c["fg"], weight="700"))
        out.append(_t(804, yy + 38, sub, 8.4, c["muted"]))
        yy += 64

    out.append(_r(770, 580, 370, 95, c["note"], c["note_s"], rx=10))
    out.append(_t(786, 606, "与 E5 边界", 10.5, c["fg"], weight="700"))
    out.append(_t(786, 628, "架构、容量、API、瓶颈与系统设计模板在 E5；", 8.6, c["muted"]))
    out.append(_t(786, 644, "本章只做本方向业务目标、指标、取舍与算力前提", 8.6, c["muted"]))
    out.append(_t(786, 660, "的表达，不列题单、不重复模板。", 8.6, c["muted"]))

    out.append(
        _t(
            40,
            676,
            "构造示例，不是面试评分标准或就业结论；真实面试环节、在线评测与 ATS 只入 L3 地图并逐行“未验证”。",
            8.6,
            c["muted"],
        )
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


FIGURES = {
    "fig-c16-1-question-to-answer": _fig1,
    "fig-c16-2-scenario-steps": _fig2,
}


def main(out: str | None = None) -> list[Path]:
    base = Path(out) if out else Path(__file__).resolve().parents[4] / "book" / "track-c" / "assets" / "images" / "c16"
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
