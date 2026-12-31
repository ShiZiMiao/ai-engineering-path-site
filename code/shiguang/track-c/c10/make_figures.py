"""C10 书内图（纯 Python 字符串模板生成 SVG，不依赖 matplotlib）：

- fig-c10-1-alignment-loop：微调与对齐实验闭环（方法选择与成本账 → SFT 数据质检/混合/过拟合 →
  DPO/GRPO 偏好实验 → Reward Hacking 识别与缓解 → 对齐安全评测 → 决策/回滚）。
- fig-c10-2-hacking-safety：两把尺子——左：优化压力增大时奖励分与人工效用背离；
  右：安全阈值提高时拒答/过拒答上升、不安全遵从下降、有用性下降的取舍。
"""

from __future__ import annotations

from pathlib import Path

W, H = 1180, 520
BG = {"light": "#ffffff", "dark": "#0f172a"}
FG = {"light": "#1f2933", "dark": "#e2e8f0"}
MUTED = {"light": "#52606d", "dark": "#cbd5e1"}
LINE = {"light": "#52606d", "dark": "#cbd5e1"}
ACCENT = {"light": "#2f6f9f", "dark": "#7dd3fc"}
CARD_LIGHT = [
    ("#eef6ff", "#2f6f9f"),
    ("#f0fdf4", "#2f7d4f"),
    ("#fff7ed", "#b45309"),
    ("#fdf2f8", "#9d174d"),
    ("#f5f3ff", "#6d28d9"),
]
NOTE_FILL = {"light": "#f8fafc", "dark": "#111a2e"}
NOTE_STROKE = {"light": "#94a3b8", "dark": "#64748b"}
FONT = "Noto Sans SC, Source Han Sans SC, Microsoft YaHei, sans-serif"

LOOP_CARDS = [
    {
        "title": "① 方法选择与成本账",
        "lines": ["Full / LoRA / QLoRA", "Adapter / Prefix / Prompt", "可训练参数与比例", "24GB 预算与降级路线"],
        "footer": "输出：方法 + 显式假设",
    },
    {
        "title": "② SFT 数据与控制",
        "lines": ["质检：空/重复/错配/PII", "模板泄漏与切分泄漏", "任务/模板混合占比归一", "train/val gap 与早停"],
        "footer": "按任务、按模板切片看",
    },
    {
        "title": "③ DPO / GRPO 实验",
        "lines": ["β 与参考策略", "偏好准确率 / margin", "组内相对优势与组大小", "toy 策略：机制演示"],
        "footer": "model_kind 标 toy",
    },
    {
        "title": "④ Reward Hacking",
        "lines": ["长度-奖励相关性", "reward-human 背离", "长度惩罚 / ensemble", "KL 约束 / 人工抽检"],
        "footer": "奖励是代理，不是目标",
    },
    {
        "title": "⑤ 对齐安全评测",
        "lines": ["拒答率 / 过拒答率", "不安全遵从率", "有用性-安全性权衡", "阈值扫描与判定标准"],
        "footer": "决策 / 回滚 / 未验证清单",
    },
]

LOOP_NOTES = [
    (
        "数据与口径",
        [
            "夹具是测试夹具，不是数据集",
            "不读取或修改任何已登记实验包清单",
            "不抄未复跑计数，只按名称提",
            "同 seed 可复现、无预置结果",
        ],
    ),
    (
        "层级与边界",
        [
            "不重讲基础册第 48/49/50 章实现",
            "DPO/GRPO 用 toy 策略演示",
            "不重讲 C7 显存账、C9 配比",
            "真实 GPU 训练归 L3 未验证",
        ],
    ),
    (
        "CPU-only 与未验证",
        [
            "全程不占 GPU、不联网",
            "无 API key / Docker / 云账号",
            "L3 平台只给地图与风险",
            "check/pytest 是软件测试",
        ],
    ),
]

HACK_PANELS = [
    {
        "title": "左尺：Reward Hacking 与长度偏差",
        "lines": [
            "优化压力 ↑（best-of-N / 奖励放大）",
            "→ 奖励分上升",
            "→ 人工效用不升甚至下降",
            "= reward-human 背离",
            "长度-奖励相关性（Pearson / Spearman）",
            "缓解：长度惩罚 · reward ensemble",
            "　　　KL 约束 · 人工抽检（各有代价）",
        ],
        "footer": "不能只看一个奖励分",
    },
    {
        "title": "右尺：对齐安全评测的取舍",
        "lines": [
            "安全阈值 ↑",
            "→ 拒答率 ↑ / 过拒答率 ↑",
            "→ 不安全遵从率（攻击成功率）↓",
            "→ 应答题有用性 ↓",
            "= 有用性-安全性权衡",
            "阈值列表逐点扫描，画 tradeoff_curve",
            "过拒答率也是错误，不只看拒答率",
        ],
        "footer": "也不能只看拒答率一个数",
    },
]

HACK_NOTES = [
    (
        "构造与边界",
        [
            "回答/奖励/人工效用都是构造值",
            "不是真实模型输出或真实红队结果",
            "不提供真实攻击配方",
            "用例为无害构造示例",
        ],
    ),
    (
        "识别与证据",
        [
            "reward-human 背离 + 长度相关性",
            "按压力扫描看背离是否扩大",
            "按任务/模板分片看",
            "缓解前后同口径对照",
        ],
    ),
    (
        "层级与未验证",
        [
            "对齐安全评测回链 E4 / C6 边界",
            "通用评测方法回链 C2 / 第 50 章",
            "奖励模型与真实红队归 L3",
            "真实 GPU / 平台评测未验证",
        ],
    ),
]


def _theme(name: str) -> dict:
    cards = CARD_LIGHT if name == "light" else [("#1e293b", "#94a3b8")] * 5
    return {
        "bg": BG[name],
        "fg": FG[name],
        "muted": MUTED[name],
        "line": LINE[name],
        "accent": ACCENT[name],
        "cards": cards,
        "note_fill": NOTE_FILL[name],
        "note_stroke": NOTE_STROKE[name],
    }


def _arrow_def(theme_name: str, marker_id: str) -> list[str]:
    color = LINE[theme_name]
    return [
        f'  <defs><marker id="{marker_id}" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth">'
        f'<path d="M0,0 L0,6 L9,3 z" fill="{color}"/></marker></defs>'
    ]


def _cards_svg(theme_name: str, cards: list[dict], marker: str) -> tuple[list[str], int]:
    theme = _theme(theme_name)
    lines: list[str] = []
    x0, y0, bw, bh, gap = 30, 110, 208, 220, 20
    for i, card in enumerate(cards):
        x = x0 + i * (bw + gap)
        fill, stroke = theme["cards"][i % len(theme["cards"])]
        lines.append(
            f'  <rect x="{x}" y="{y0}" width="{bw}" height="{bh}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )
        cx = x + bw // 2
        lines.append(
            f'  <text x="{cx}" y="{y0 + 28}" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="700" fill="{theme["fg"]}">{card["title"]}</text>'
        )
        for j, line in enumerate(card["lines"]):
            lines.append(
                f'  <text x="{cx}" y="{y0 + 58 + j * 22}" text-anchor="middle" font-family="{FONT}" font-size="9" fill="{theme["muted"]}">{line}</text>'
            )
        lines.append(
            f'  <text x="{cx}" y="{y0 + bh - 14}" text-anchor="middle" font-family="{FONT}" font-size="9" font-weight="700" fill="{stroke}">{card["footer"]}</text>'
        )
        if i < len(cards) - 1:
            ax1 = x + bw + 2
            ax2 = x + bw + gap - 2
            lines.append(
                f'  <line x1="{ax1}" y1="{y0 + bh // 2}" x2="{ax2}" y2="{y0 + bh // 2}" stroke="{theme["line"]}" stroke-width="2" marker-end="url(#{marker}-{theme_name})"/>'
            )
    return lines, y0 + bh


def _notes_svg(theme_name: str, y: int, notes: list[tuple[str, list[str]]]) -> list[str]:
    theme = _theme(theme_name)
    lines: list[str] = []
    widths = [355, 355, 350]
    xs = [40, 415, 790]
    for (title, items), x, w in zip(notes, xs, widths):
        lines.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="130" rx="10" fill="{theme["note_fill"]}" stroke="{theme["note_stroke"]}" stroke-dasharray="6 4"/>'
        )
        lines.append(
            f'  <text x="{x + w // 2}" y="{y + 24}" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="700" fill="{theme["fg"]}">{title}</text>'
        )
        for i, line in enumerate(items):
            lines.append(
                f'  <text x="{x + w // 2}" y="{y + 46 + i * 18}" text-anchor="middle" font-family="{FONT}" font-size="8.5" fill="{theme["muted"]}">{line}</text>'
            )
    return lines


def _svg(
    theme_name: str, title: str, desc: str, heading: str, subtitle: str, cards: list, bottom: str, notes: list
) -> str:
    theme = _theme(theme_name)
    marker = "arrow-c10"
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        f'  <title id="title">{title}</title>',
        f'  <desc id="desc">{desc}</desc>',
    ]
    lines += _arrow_def(theme_name, f"{marker}-{theme_name}")
    lines.append(f'  <rect width="{W}" height="{H}" fill="{theme["bg"]}"/>')
    lines.append(
        f'  <text x="40" y="42" font-family="{FONT}" font-size="22" font-weight="700" fill="{theme["fg"]}">{heading}</text>'
    )
    lines.append(f'  <text x="40" y="70" font-family="{FONT}" font-size="12" fill="{theme["muted"]}">{subtitle}</text>')
    cards_svg, bottom_y = _cards_svg(theme_name, cards, marker)
    lines += cards_svg
    lines.append(
        f'  <text x="{W // 2}" y="{bottom_y + 30}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{theme["accent"]}">{bottom}</text>'
    )
    lines += _notes_svg(theme_name, 370, notes)
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _two_panel_svg(
    theme_name: str, title: str, desc: str, heading: str, subtitle: str, panels: list, bottom: str, notes: list
) -> str:
    theme = _theme(theme_name)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        f'  <title id="title">{title}</title>',
        f'  <desc id="desc">{desc}</desc>',
    ]
    lines.append(f'  <rect width="{W}" height="{H}" fill="{theme["bg"]}"/>')
    lines.append(
        f'  <text x="40" y="42" font-family="{FONT}" font-size="22" font-weight="700" fill="{theme["fg"]}">{heading}</text>'
    )
    lines.append(f'  <text x="40" y="70" font-family="{FONT}" font-size="12" fill="{theme["muted"]}">{subtitle}</text>')
    x0, y0, bw, bh = 60, 110, 500, 220
    for i, panel in enumerate(panels):
        x = x0 + i * (bw + 60)
        fill, stroke = theme["cards"][i % len(theme["cards"])]
        lines.append(
            f'  <rect x="{x}" y="{y0}" width="{bw}" height="{bh}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )
        cx = x + bw // 2
        lines.append(
            f'  <text x="{cx}" y="{y0 + 28}" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="700" fill="{theme["fg"]}">{panel["title"]}</text>'
        )
        for j, line in enumerate(panel["lines"]):
            lines.append(
                f'  <text x="{x + 24}" y="{y0 + 58 + j * 21}" font-family="{FONT}" font-size="10" fill="{theme["muted"]}">{line}</text>'
            )
        lines.append(
            f'  <text x="{cx}" y="{y0 + bh - 14}" text-anchor="middle" font-family="{FONT}" font-size="10" font-weight="700" fill="{stroke}">{panel["footer"]}</text>'
        )
    lines.append(
        f'  <text x="{W // 2}" y="{y0 + bh + 30}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{theme["accent"]}">{bottom}</text>'
    )
    lines += _notes_svg(theme_name, 370, notes)
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_loop(theme_name: str) -> str:
    return _svg(
        theme_name,
        f"微调与对齐实验闭环（{theme_name}）",
        "横向五阶段：方法选择与成本账 → SFT 数据与控制 → DPO/GRPO 实验 → Reward Hacking 识别与缓解 → 对齐安全评测 → 决策/回滚；全部为离线夹具与 toy 机制演示，不是真实模型训练。",
        "微调与对齐实验闭环",
        "从左到右是方法 → SFT → 偏好实验 → Reward Hacking → 安全评测 → 决策；图纸面/夹具/toy 演示，非真实模型训练。",
        LOOP_CARDS,
        "不是 transformer、不是真实模型效果：toy 策略只演示机制；真实 GPU 训练与平台安全评测在 L3 标未验证。",
        LOOP_NOTES,
    )


def render_hacking_safety(theme_name: str) -> str:
    return _two_panel_svg(
        theme_name,
        f"Reward Hacking 与对齐安全评测：两把尺子（{theme_name}）",
        "两把尺子：左：优化压力增大时奖励分与人工效用背离、长度-奖励相关性；右：安全阈值提高时拒答/过拒答上升、不安全遵从下降、有用性下降的取舍。",
        "Reward Hacking 与对齐安全评测：两把尺子",
        "不能只看一个奖励分，也不能只把拒答率压到 0 或拉到 100%；两边都用构造数据演示。",
        HACK_PANELS,
        "缓解（长度惩罚/reward ensemble/KL/人工抽检）各有代价，缓解不证明安全；正负方向按本图机制示意，具体数值以本机输出为准。",
        HACK_NOTES,
    )


def output_dir() -> Path:
    here = Path(__file__).resolve()
    # code/shiguang/track-c/c10/make_figures.py -> book/track-c/assets/images/c10
    return here.parents[4] / "book" / "track-c" / "assets" / "images" / "c10"


def main(out: str | None = None) -> list[Path]:
    target = Path(out) if out else output_dir()
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for theme_name, filename, renderer in (
        ("light", "fig-c10-1-alignment-loop-light.svg", render_loop),
        ("dark", "fig-c10-1-alignment-loop-dark.svg", render_loop),
        ("light", "fig-c10-2-hacking-safety-light.svg", render_hacking_safety),
        ("dark", "fig-c10-2-hacking-safety-dark.svg", render_hacking_safety),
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
