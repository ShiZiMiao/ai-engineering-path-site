"""C9 书内图（纯 Python 字符串模板生成 SVG，不依赖 matplotlib）：

- fig-c09-1-cpt-loop：继续预训练（CPT）机制演示与评估闭环（配比与阶段 → CPT 设置 →
  toy 计数模拟 → 前后评估与遗忘 → 决策与回滚）。
- fig-c09-2-longctx：长上下文扩窗路线（原训练长度 → 位置缩放 → 长度分桶与打包 →
  O(T²) 成本估算 → 评估探针）。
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

CPT_CARDS = [
    {
        "title": "① 配比与阶段计划",
        "lines": ["权重归一化 · 温度采样", "有效轮次与过采样检查", "主训练阶段 + 退火阶段", "阶段份额和为 1"],
        "footer": "输入：可信语料清单（C8）",
    },
    {
        "title": "② CPT 设置",
        "lines": ["起始权重 / token 预算", "小学习率与衰减 · 显式参数", "回放比例 Replay", "训练前冻结评测集"],
        "footer": "只讲配置，不训练真实模型",
    },
    {
        "title": "③ toy 计数模拟",
        "lines": ["字符 bigram 计数 + 衰减", "model_kind 标 toy", "not_transformer: true", "before/after 由夹具实算"],
        "footer": "机制演示，不是真实模型",
    },
    {
        "title": "④ 前后评估与遗忘",
        "lines": ["目标领域 held-out loss", "通用探针 loss", "forgetting_delta", "同 seed 可复现"],
        "footer": "遗忘是机制演示，不是实测",
    },
    {
        "title": "⑤ 决策与回滚",
        "lines": ["回放 / 小学习率 / 早停", "checkpoint 选择", "超风险阈值则回退", "写未验证清单"],
        "footer": "输出：方案 + 风险",
    },
]

LONGCTX_CARDS = [
    {
        "title": "① 原训练长度",
        "lines": ["train_len = 4096", "rope_theta / head_dim", "扩窗基准，不是目标"],
        "footer": "起点：已有基座模型",
    },
    {
        "title": "② 位置缩放",
        "lines": [
            "PI：位置乘 train/target",
            "RoPE scaling：linear 因子",
            "NTK-aware：调 base θ",
            "参数显式，不内置默认",
        ],
        "footer": "选一种；参数对照",
    },
    {
        "title": "③ 长度分桶与打包",
        "lines": ["short / medium / long 占比", "三桶占比和为 1", "长文档占比 ≤ 上限", "长短混合；打包/截断检查"],
        "footer": "长上下文数据配比",
    },
    {
        "title": "④ O(T²) 成本估算",
        "lines": ["注意力对数 ∝ T²", "因果：L×H×T×(T+1)/2", "KV 量级估算", "estimated / assumptions"],
        "footer": "纸面量级，非实测显存",
    },
    {
        "title": "⑤ 评估探针",
        "lines": ["长文档检索定位探针", "通用能力退化评测", "训练前冻结评测集", "真实训练归 L3 未验证"],
        "footer": "输出：方案 + 未验证项",
    },
]

CPT_NOTES = [
    (
        "数据与口径",
        [
            "夹具是测试夹具，不是数据集",
            "不读取或修改任何已登记实验包清单",
            "不引用已登记实验包的读数",
            "唯一 seed 可复现、无预置结果",
        ],
    ),
    (
        "层级与边界",
        [
            "继续预训练与灾难性遗忘（CPT）",
            "不重讲基础册第 48 章 SFT/LoRA",
            "对齐实验（C10）只留接口",
            "真实多卡 CPT 属 L3 未验证",
        ],
    ),
    (
        "CPU-only 与未验证",
        [
            "全程不占 GPU、不联网",
            "无 API key / Docker / 云账号",
            "L3 真实框架只给地图与风险",
            "check/pytest 是软件测试",
        ],
    ),
]

LONGCTX_NOTES = [
    (
        "方法与口径",
        [
            "PI 压缩位置索引回训练区间",
            "linear 缩放位置/频率",
            "NTK-aware 调 base theta（只对照）",
            "YaRN / FlashAttention 只入 L3 地图",
        ],
    ),
    (
        "数据配比",
        ["长文档要有真实长程依赖", "长短混合避免通用退化", "分桶占比守恒、长占比设上限", "长度课程：先短后长"],
    ),
    (
        "边界与未验证",
        [
            "长上下文训练：位置缩放与数据配比",
            "O(T²) 回链基础册第 44 章与 C7",
            "KV cache 推理成本回链 C12",
            "真实长上下文训练 = L3 未验证",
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
    marker = "arrow-c09"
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


def render_cpt(theme_name: str) -> str:
    return _svg(
        theme_name,
        f"继续预训练（CPT）机制演示与评估闭环（{theme_name}）",
        "横向五阶段：配比与阶段计划 → CPT 设置 → toy 计数模拟 → 前后评估与遗忘 → 决策与回滚；toy 计数模拟不是 transformer、不是真实模型效果。",
        "继续预训练（CPT）机制演示与评估闭环",
        "从左到右是配比 → CPT → toy 机制演示 → 评估 → 决策；图纸面/夹具演示，非真实模型训练。",
        CPT_CARDS,
        "配比不是免费：目标领域 loss 下降可能伴随通用探针 loss 上升；本章用 toy 计数模拟演示因果链，不宣称真实模型效果。",
        CPT_NOTES,
    )


def render_longctx(theme_name: str) -> str:
    return _svg(
        theme_name,
        f"长上下文扩窗路线：位置缩放、长度分桶与成本估算（{theme_name}）",
        "横向五阶段：原训练长度 → 位置缩放（PI / RoPE scaling）→ 长度分桶与打包 → O(T²) 成本估算 → 评估探针；全部 estimated，非真实训练。",
        "长上下文扩窗路线：位置缩放、长度分桶与成本估算",
        "从原训练长度到目标长度：位置缩放 → 长度分桶 → O(T²) 成本 → 评估探针；全部 estimated，不是真实训练。",
        LONGCTX_CARDS,
        "长上下文 ≠ 长记忆 ≠ 一定用得上远处信息；位置缩放与分桶只是纸面算账，不训练真实模型。",
        LONGCTX_NOTES,
    )


def output_dir() -> Path:
    here = Path(__file__).resolve()
    # code/shiguang/track-c/c09/make_figures.py -> repo/book/track-c/assets/images/c09
    return here.parents[4] / "book" / "track-c" / "assets" / "images" / "c09"


def main(out: str | None = None) -> list[Path]:
    target = Path(out) if out else output_dir()
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for theme_name, filename, renderer in (
        ("light", "fig-c09-1-cpt-loop-light.svg", render_cpt),
        ("dark", "fig-c09-1-cpt-loop-dark.svg", render_cpt),
        ("light", "fig-c09-2-longctx-light.svg", render_longctx),
        ("dark", "fig-c09-2-longctx-dark.svg", render_longctx),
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
