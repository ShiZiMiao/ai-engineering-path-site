"""C8 书内图（纯 Python 生成 SVG，不依赖 matplotlib）：

- fig-c08-1-pipeline：大规模预训练数据流水线（7 个阶段：来源登记与许可门槛 →
  基础清洗[回链] → 全局精确去重 → 近重复去重 → 质量过滤/分类器 → 去污染 → 切分/封包）；
  标出分片并行、全局归约与 manifest 留痕。
- fig-c08-2-decontam：大规模去污染级联（评测集登记表 → 精确子串 → n-gram 包含率 →
  近似候选/canary → 人工复核与报告），底部标时间切分/来源隔离与残余风险。
"""

from __future__ import annotations

from pathlib import Path

W, H = 1180, 540

THEMES = {
    "light": {
        "bg": "#ffffff",
        "fg": "#1f2933",
        "muted": "#52606d",
        "line": "#52606d",
        "accent": "#2f6f9f",
        "cards": [
            ("#eef6ff", "#2f6f9f"),
            ("#f0fdf4", "#2f7d4f"),
            ("#fff7ed", "#b45309"),
            ("#fdf2f8", "#9d174d"),
            ("#f5f3ff", "#6d28d9"),
            ("#ecfeff", "#0e7490"),
            ("#fef2f2", "#b91c1c"),
        ],
        "note_fill": "#f8fafc",
        "note_stroke": "#94a3b8",
    },
    "dark": {
        "bg": "#0f172a",
        "fg": "#e2e8f0",
        "muted": "#cbd5e1",
        "line": "#cbd5e1",
        "accent": "#7dd3fc",
        "cards": [
            ("#1e293b", "#94a3b8"),
            ("#1e293b", "#94a3b8"),
            ("#1e293b", "#94a3b8"),
            ("#1e293b", "#94a3b8"),
            ("#1e293b", "#94a3b8"),
            ("#1e293b", "#94a3b8"),
            ("#1e293b", "#94a3b8"),
        ],
        "note_fill": "#111a2e",
        "note_stroke": "#64748b",
    },
}

FONT = "Noto Sans SC, Source Han Sans SC, Microsoft YaHei, sans-serif"

PIPELINE = [
    {
        "title": "① 来源登记与许可",
        "lines": ["来源名 / 许可 / 快照", "许可不明整源排除", "逐源记录丢量", "来源级台账"],
        "footer": "输入：来源清单",
    },
    {
        "title": "② 基础清洗（回链）",
        "lines": ["去 HTML / 空白 / 短文本", "统一品类别名", "PII 占位符处理", "只在大规模讲差异"],
        "footer": "不重讲：见 C1",
    },
    {
        "title": "③ 全局精确去重",
        "lines": ["规范化 + SHA-256", "按内容哈希分区", "同哈希必到同一归约端", "只留首条、计数"],
        "footer": "分片并行 + 全局归约",
    },
    {
        "title": "④ 近重复去重",
        "lines": ["shingle → MinHash 签名", "band/row 分桶 → 候选对", "Jaccard ≥ 阈值再判", "避免全量两两比较"],
        "footer": "分片并行 + 候选验证",
    },
    {
        "title": "⑤ 质量过滤/分类器",
        "lines": ["规则过滤先去明显低质", "最小分类器 + 显式阈值", "看 precision/recall", "分来源/领域复核"],
        "footer": "保留/丢弃 + 计数",
    },
    {
        "title": "⑥ 去污染",
        "lines": ["评测集登记表(版本/哈希)", "精确 → n-gram → 近似", "canary / 时间切分", "额外命中人工复核"],
        "footer": "命中 + 残余风险",
    },
    {
        "title": "⑦ 切分/封包",
        "lines": ["带 split 的语料", "只按 train/val/test 切", "交付清单 manifest", "交下一章配比实验"],
        "footer": "输出：可信语料",
    },
]

DECONTAM = [
    {
        "title": "① 评测集登记表",
        "lines": ["名称 / 版本 / 哈希", "冻结，不被改写", "与清单版本一致", "缺登记 → skip 写原因"],
        "footer": "入口：评测集元数据",
    },
    {
        "title": "② 精确子串",
        "lines": ["规范化后互为子串", "逐字复制最容易抓", "漏改写/翻译/模板", "记命中与 doc_id"],
        "footer": "第一道：精确",
    },
    {
        "title": "③ n-gram 包含率",
        "lines": ["字符 5-gram 集合", "评测项被覆盖比例", "长度感知阈值", "阈值显式传入"],
        "footer": "第二道：近似",
    },
    {
        "title": "④ 近似候选 / Canary",
        "lines": ["MinHash + LSH 候选", "canary 哨兵样本", "时间切分 / 来源隔离", "标出额外命中"],
        "footer": "第三、四道",
    },
    {
        "title": "⑤ 人工复核与报告",
        "lines": ["extra_hits 逐条复核", "pre_post_eval 记 skip", "写残余风险", "交付审计报告"],
        "footer": "输出：报告 + 追问",
    },
]


def _notes(theme: dict, y: int, notes: list[tuple[str, list[str]]]) -> list[str]:
    out: list[str] = []
    widths = [355, 355, 350]
    xs = [40, 415, 790]
    for (title, lines), x, w in zip(notes, xs, widths):
        out.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="130" rx="10" fill="{theme["note_fill"]}" stroke="{theme["note_stroke"]}" stroke-dasharray="6 4"/>'
        )
        out.append(
            f'  <text x="{x + w // 2}" y="{y + 24}" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="700" fill="{theme["fg"]}">{title}</text>'
        )
        for i, line in enumerate(lines):
            out.append(
                f'  <text x="{x + w // 2}" y="{y + 46 + i * 18}" text-anchor="middle" font-family="{FONT}" font-size="8.5" fill="{theme["muted"]}">{line}</text>'
            )
    return out


def _arrow_def(theme_name: str, marker_id: str) -> list[str]:
    color = THEMES[theme_name]["line"]
    return [
        f'  <defs><marker id="{marker_id}" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth">'
        f'<path d="M0,0 L0,6 L9,3 z" fill="{color}"/></marker></defs>'
    ]


def render_pipeline(theme_name: str) -> str:
    theme = THEMES[theme_name]
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        f'  <title id="title">大规模预训练数据流水线（{theme_name}）</title>',
        '  <desc id="desc">横向七阶段：来源登记与许可 → 基础清洗（回链）→ 全局精确去重 → 近重复去重 → 质量过滤/分类器 → 去污染 → 切分/封包；标出分片并行、全局归约与 manifest 留痕。</desc>',
    ]
    lines += _arrow_def(theme_name, f"arrow-c08-1-{theme_name}")
    lines.append(f'  <rect width="{W}" height="{H}" fill="{theme["bg"]}"/>')
    lines.append(
        f'  <text x="40" y="42" font-family="{FONT}" font-size="22" font-weight="700" fill="{theme["fg"]}">大规模预训练数据流水线：从来源登记到可交付语料</text>'
    )
    lines.append(
        f'  <text x="40" y="70" font-family="{FONT}" font-size="12" fill="{theme["muted"]}">实线：主流程；节点下方标要求；测试夹具/构造场景，不是真实平台读数。基础清洗只回链，不重讲。</text>'
    )
    x0, y0, bw, bh, gap = 18, 110, 148, 200, 18
    for i, card in enumerate(PIPELINE):
        x = x0 + i * (bw + gap)
        fill, stroke = theme["cards"][i % len(theme["cards"])]
        lines.append(
            f'  <rect x="{x}" y="{y0}" width="{bw}" height="{bh}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )
        cx = x + bw // 2
        lines.append(
            f'  <text x="{cx}" y="{y0 + 26}" text-anchor="middle" font-family="{FONT}" font-size="10" font-weight="700" fill="{theme["fg"]}">{card["title"]}</text>'
        )
        for j, line in enumerate(card["lines"]):
            lines.append(
                f'  <text x="{cx}" y="{y0 + 54 + j * 19}" text-anchor="middle" font-family="{FONT}" font-size="8.5" fill="{theme["muted"]}">{line}</text>'
            )
        lines.append(
            f'  <text x="{cx}" y="{y0 + bh - 12}" text-anchor="middle" font-family="{FONT}" font-size="8.5" font-weight="700" fill="{stroke}">{card["footer"]}</text>'
        )
        if i < len(PIPELINE) - 1:
            ax1 = x + bw + 2
            ax2 = x + bw + gap - 2
            lines.append(
                f'  <line x1="{ax1}" y1="{y0 + bh // 2}" x2="{ax2}" y2="{y0 + bh // 2}" stroke="{theme["line"]}" stroke-width="2" marker-end="url(#arrow-c08-1-{theme_name})"/>'
            )
    lines.append(
        f'  <text x="{W // 2}" y="{y0 + bh + 32}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{theme["accent"]}">manifest 在每个阶段留痕：来源/许可/快照/哈希/流水分片与计数；分片并行处理，全局精确去重按内容哈希分区归约</text>'
    )
    notes = [
        (
            "回链与只读边界",
            [
                "基础清洗与切分：回链 C1 与基础册第 47 章",
                "去重 Jaccard/shingle 定义：回链基础册第 47 章",
                "污染定义与基础检测：回链基础册第 46/50 章与 C2",
                "不读取、不生成、不修改已登记实验包清单",
            ],
        ),
        (
            "口径与红线",
            [
                "每次运行先核对计数守恒：raw→去重→质量→去污染→split",
                "去重在切分前、污染检查在训练前；先清洗再去重",
                "夹具不是数据集；阈值/k/bands/rows/seed 必须显式",
                "skip 不等于通过；ok_with_skip 不等于通过",
            ],
        ),
        (
            "构造与 L3 未验证边界",
            [
                "本图是构造流程示意，不是某平台实测",
                "真实 Spark/Ray/Beam/Dask 平台只入 L3 地图",
                "真实大规模分片耗时/峰值内存未验证",
                "无 GPU、无 API key、无云账号也能跑通 L1/L2",
            ],
        ),
    ]
    lines += _notes(theme, 360, notes)
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_decontam(theme_name: str) -> str:
    theme = THEMES[theme_name]
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        f'  <title id="title">大规模去污染级联检测（{theme_name}）</title>',
        '  <desc id="desc">横向五阶段：评测集登记表 → 精确子串 → n-gram 包含率 → 近似候选/canary → 人工复核与报告；底部标时间切分/来源隔离与残余风险。</desc>',
    ]
    lines += _arrow_def(theme_name, f"arrow-c08-2-{theme_name}")
    lines.append(f'  <rect width="{W}" height="{H}" fill="{theme["bg"]}"/>')
    lines.append(
        f'  <text x="40" y="42" font-family="{FONT}" font-size="22" font-weight="700" fill="{theme["fg"]}">大规模去污染：把评测集挡在训练之外</text>'
    )
    lines.append(
        f'  <text x="40" y="70" font-family="{FONT}" font-size="12" fill="{theme["muted"]}">级联检测，单一方法不够；本章不训练模型，pre_post_eval 固定记 skip 并写原因。</text>'
    )
    x0, y0, bw, bh, gap = 30, 110, 208, 220, 20
    for i, card in enumerate(DECONTAM):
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
        if i < len(DECONTAM) - 1:
            ax1 = x + bw + 2
            ax2 = x + bw + gap - 2
            lines.append(
                f'  <line x1="{ax1}" y1="{y0 + bh // 2}" x2="{ax2}" y2="{y0 + bh // 2}" stroke="{theme["line"]}" stroke-width="2" marker-end="url(#arrow-c08-2-{theme_name})"/>'
            )
    lines.append(
        f'  <text x="{W // 2}" y="{y0 + bh + 30}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{theme["accent"]}">时间切分与来源隔离作为并行防线：先按时间/来源分开再查；额外命中（extra_hits）必须人工复核</text>'
    )
    notes = [
        (
            "级联各道漏什么",
            [
                "精确子串：只抓逐字复制，漏改写/翻译/模板",
                "n-gram 包含率：短文本阈值要按长度调，可能误报",
                "近似候选：MinHash/LSH 召回受参数影响",
                "canary：只对逐字记忆的哨兵样本有效",
            ],
        ),
        (
            "skip 口径",
            [
                "缺 benchmark → 对应检查 skip 并写原因",
                "pre_post_eval 固定 {status: skip, reason: 必填}",
                "skip 不等于通过；ok_with_skip 退 1",
                "报告中从不把 skip 写成 pass",
            ],
        ),
        (
            "边界与回链",
            [
                "污染定义与基础检测：基础册第 46/50 章与 C2",
                "本章讲流水线级去污染与清单，不重讲基础检测",
                "检测是证据不是判决：命中≠模型一定背过",
                "不编造去污染前后模型分数",
            ],
        ),
    ]
    lines += _notes(theme, 370, notes)
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def output_dir() -> Path:
    here = Path(__file__).resolve()
    # code/shiguang/track-c/c08/make_figures.py -> repo/book/track-c/assets/images/c08
    return here.parents[4] / "book" / "track-c" / "assets" / "images" / "c08"


def main(out: str | None = None) -> list[Path]:
    target = Path(out) if out else output_dir()
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for theme_name, filename, renderer in (
        ("light", "fig-c08-1-pipeline-light.svg", render_pipeline),
        ("dark", "fig-c08-1-pipeline-dark.svg", render_pipeline),
        ("light", "fig-c08-2-decontam-light.svg", render_decontam),
        ("dark", "fig-c08-2-decontam-dark.svg", render_decontam),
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
