"""生成第 10 章图 10.1–10.4 的 light/dark SVG。

用法：在本目录执行 `python make_figures.py`；输出写到
`book/assets/images/chl10/`。图 10.5 是正文 Mermaid，不在此脚本。

脚本用标准库拼矩形、文字、折线与箭头；提交的 SVG 是同一结构的校准版，
读者可用本脚本重生成底稿。图中曲线是趋势示意，不是本机读数；本机读数由
`main.py scaling`/`mixture` 写出的 CSV 回填。
"""

from __future__ import annotations

from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "book" / "assets" / "images" / "chl10"

LIGHT = {
    "bg": "#ffffff",
    "title": "#111827",
    "text": "#374151",
    "muted": "#6b7280",
    "line": "#94a3b8",
    "blue": "#3b82f6",
    "blue_fill": "#eef2ff",
    "blue_text": "#3730a3",
    "green_fill": "#f0fdf4",
    "green": "#86efac",
    "green_text": "#166534",
    "amber_fill": "#fef3c7",
    "amber": "#f59e0b",
    "amber_text": "#92400e",
    "purple_fill": "#f5f3ff",
    "purple": "#c4b5fd",
    "purple_text": "#4c1d95",
}

DARK = {
    "bg": "#0f172a",
    "title": "#f8fafc",
    "text": "#e5e7eb",
    "muted": "#94a3b8",
    "line": "#94a3b8",
    "blue": "#60a5fa",
    "blue_fill": "#172554",
    "blue_text": "#bfdbfe",
    "green_fill": "#052e16",
    "green": "#4ade80",
    "green_text": "#bbf7d0",
    "amber_fill": "#451a03",
    "amber": "#f59e0b",
    "amber_text": "#fde68a",
    "purple_fill": "#1e1b4b",
    "purple": "#7c3aed",
    "purple_text": "#ddd6fe",
}


class Canvas:
    def __init__(
        self,
        theme: dict[str, str],
        width: int = 960,
        height: int = 400,
        label: str = "示意图",
    ) -> None:
        self.theme = theme
        self.width = width
        self.height = height
        self.label = label
        self.parts: list[str] = []

    def text(
        self,
        x: int,
        y: int,
        value: str,
        size: int = 14,
        fill: str | None = None,
        anchor: str = "start",
        weight: str = "400",
    ) -> None:
        self.parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or self.theme["text"]}" text-anchor="{anchor}" '
            'font-family="system-ui, Segoe UI, sans-serif">'
            f"{escape(value)}</text>"
        )

    def rect(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        fill: str,
        stroke: str,
        width: float = 1.5,
        rx: int = 10,
    ) -> None:
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'
        )

    def line(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        color: str,
        width: float = 2.0,
        dash: str | None = None,
    ) -> None:
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{color}" stroke-width="{width}"{extra}/>'
        )

    def polyline(
        self, points: str, color: str, width: float = 3.0, dash: str | None = None
    ) -> None:
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="{width}"{extra}/>'
        )

    def render(self) -> str:
        body = "\n  ".join(self.parts)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
            f'role="img" aria-label="{escape(self.label)}">\n'
            f'  <rect width="{self.width}" height="{self.height}" fill="{self.theme["bg"]}"/>\n'
            f"  {body}\n</svg>\n"
        )


def figure_next_token(theme: dict[str, str]) -> str:
    c = Canvas(theme, height=380, label="下一个 token 预测示意")
    c.text(48, 44, "下一个 token 预测：给前文，猜下一个", 24, theme["title"], weight="700")
    c.text(
        48,
        72,
        "模型输出整个词表上的概率分布；正确 token 的概率越低，loss 越大。",
        14,
        theme["muted"],
    )
    tokens = ["K87", "87", "键", "机械", "键盘", "九成新", "青轴", "箱说全"]
    x = 48
    for token in tokens:
        c.rect(x, 104, 84, 44, theme["blue_fill"], theme["blue"])
        c.text(x + 42, 132, token, 16, theme["blue_text"], "middle")
        x += 94
    c.rect(x, 104, 72, 44, theme["amber_fill"], theme["amber"])
    c.text(x + 36, 132, "?", 16, theme["amber_text"], "middle")
    c.line(836, 150, 836, 190, theme["line"])
    c.rect(560, 194, 280, 58, theme["purple_fill"], theme["purple"], rx=12)
    c.text(700, 218, "语言模型", 17, theme["purple_text"], "middle")
    c.text(700, 240, "输出下一个 token 的概率", 12, theme["muted"], "middle")
    labels = [
        ("RGB（正确）", 0.42, theme["green"]),
        ("无背光", 0.27, theme["blue"]),
        ("包邮", 0.18, theme["amber"]),
    ]
    for index, (label, probability, color) in enumerate(labels):
        y = 268 + index * 36
        c.rect(48, y, 300, 26, theme["blue_fill"], theme["line"])
        c.rect(48, y, int(300 * probability), 26, color, color)
        c.text(58, y + 19, label, 13, theme["text"])
        c.text(356, y + 19, f"{probability:.2f}", 13, theme["text"])
    c.text(560, 300, "正确 token 的 loss = −log p(RGB)", 15, theme["title"])
    c.text(560, 326, "= −log 0.42 ≈ 0.87", 15, theme["title"])
    return c.render()


def figure_scaling(theme: dict[str, str]) -> str:
    c = Canvas(theme, height=420, label="Scaling Law 示意")
    c.text(48, 42, "Scaling Law：损失随规模按幂律下降", 24, theme["title"], weight="700")
    c.text(
        48,
        70,
        "示意：log-log 坐标下近似直线；具体读数由本机 scaling.csv 回填。",
        14,
        theme["muted"],
    )
    c.line(100, 340, 900, 340, theme["text"])
    c.line(100, 340, 100, 90, theme["text"])
    c.text(500, 386, "模型参数量 N（log）", 14, theme["text"], "middle")
    c.text(30, 220, "验证损失（log）", 14, theme["text"], "middle")
    for y in (150, 200, 250, 300):
        c.line(100, y, 900, y, theme["line"], 1.0, "4 4")
    c.rect(700, 90, 200, 250, theme["bg"], theme["line"])
    c.text(800, 112, "拟合区间外：外推？", 12, theme["muted"], "middle")
    c.line(160, 82, 700, 82, theme["line"], 1.5)
    c.line(160, 78, 160, 86, theme["line"], 1.5)
    c.line(700, 78, 700, 86, theme["line"], 1.5)
    c.text(430, 74, "本章小模型实验的拟合区间", 12, theme["muted"], "middle")
    c.polyline("160,140 700,240", theme["amber"], 3.0, "9 6")
    c.polyline("160,180 700,285", theme["blue"], 3.0)
    c.text(470, 224, "D 较小", 13, theme["amber_text"])
    c.text(470, 308, "D 较大：loss 更低", 13, theme["blue_text"])
    c.text(712, 332, "外推不是保证", 12, theme["muted"])
    return c.render()


def figure_mixture(theme: dict[str, str]) -> str:
    c = Canvas(theme, height=400, label="数据配比本机读数：没有出现预期交叉")
    c.text(48, 40, "数据配比：默认读数没有出现预期交叉", 23, theme["title"], weight="700")
    c.text(
        48,
        66,
        "本机试读示例读数（复跑可能不同；250 步、单 seed）：键盘 4.514/4.468/4.549；耳机 4.614/4.652/4.666。",
        13,
        theme["muted"],
    )
    c.line(110, 330, 900, 330, theme["text"])
    c.line(110, 330, 110, 100, theme["text"])
    c.text(505, 376, "训练配比（键盘 : 耳机）", 14, theme["text"], "middle")
    c.text(30, 220, "验证损失", 14, theme["text"], "middle")
    for y in (120, 180, 240, 300):
        c.line(110, y, 900, y, theme["line"], 1.0, "4 4")
    for y, label in ((124, "4.68"), (244, "4.56"), (324, "4.44")):
        c.text(100, y, label, 11, theme["muted"], "end")
    for x, label in ((190, "90 : 10"), (505, "50 : 50"), (820, "10 : 90")):
        c.text(x, 354, label, 13, theme["text"], "middle")
    c.rect(340, 76, 300, 34, theme["amber_fill"], theme["amber"], rx=10)
    c.text(
        490,
        98,
        "没有交叉：键盘 50:50 最低，耳机随权重略升",
        14,
        theme["amber_text"],
        "middle",
    )
    c.polyline("190,259 505,303 820,226", theme["blue"])
    c.polyline("190,163 505,127 820,114", theme["amber"], 3.0, "9 6")
    for x, y, value in (
        (190, 245, "4.514"),
        (505, 319, "4.468"),
        (820, 212, "4.549"),
    ):
        c.text(x, y, value, 11, theme["blue_text"], "middle")
    for x, y, value in (
        (190, 151, "4.614"),
        (505, 115, "4.652"),
        (820, 102, "4.666"),
    ):
        c.text(x, y, value, 11, theme["amber_text"], "middle")
    c.line(640, 130, 660, 130, theme["blue"], 3.0)
    c.text(668, 134, "键盘", 12, theme["blue_text"])
    c.line(640, 150, 660, 150, theme["amber"], 3.0, "9 6")
    c.text(668, 154, "耳机", 12, theme["amber_text"])
    return c.render()


def figure_moe(theme: dict[str, str]) -> str:
    c = Canvas(theme, height=420, label="MoE 路由示意")
    c.text(48, 42, "MoE：每个 token 只走少数专家", 24, theme["title"], weight="700")
    c.text(48, 70, "总参数是全部专家之和；激活参数只算实际走到的专家。", 14, theme["muted"])
    for index in range(4):
        c.rect(48, 110 + index * 60, 120, 44, theme["blue_fill"], theme["blue"])
        c.text(108, 138 + index * 60, f"token {index + 1}", 15, theme["blue_text"], "middle")
    c.rect(250, 180, 150, 84, theme["purple_fill"], theme["purple"], rx=12)
    c.text(325, 212, "Router", 17, theme["purple_text"], "middle")
    c.text(325, 236, "给每个 token 打分", 12, theme["muted"], "middle")
    for index in range(4):
        active = index == 1
        fill = theme["amber_fill"] if active else theme["green_fill"]
        stroke = theme["amber"] if active else theme["green"]
        text_color = theme["amber_text"] if active else theme["green_text"]
        label = "专家 2（激活）" if active else f"专家 {index + 1}"
        c.rect(520, 94 + index * 70, 150, 54, fill, stroke, 2.5 if active else 1.5)
        c.text(595, 126 + index * 70, label, 15, text_color, "middle")
    c.line(400, 222, 520, 191, theme["amber"], 3.0)
    c.line(400, 222, 520, 121, theme["line"], 1.5, "5 4")
    c.line(400, 222, 520, 261, theme["line"], 1.5, "5 4")
    c.line(400, 222, 520, 331, theme["line"], 1.5, "5 4")
    c.text(712, 170, "总参数 = router + 4 × 专家", 13, theme["text"])
    c.text(712, 198, "激活参数 = router + 1 × 专家", 13, theme["text"])
    c.text(712, 226, "激活参数决定单次计算量", 12, theme["muted"])
    c.text(48, 392, "路由不均时，某些专家吃满、某些闲置；本章只做路由玩具。", 13, theme["muted"])
    return c.render()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig-10-1-next-token": figure_next_token,
        "fig-10-2-scaling-law": figure_scaling,
        "fig-10-3-data-mixture": figure_mixture,
        "fig-10-4-moe-routing": figure_moe,
    }
    for name, builder in figures.items():
        for suffix, theme in (("light", LIGHT), ("dark", DARK)):
            path = OUT / f"{name}-{suffix}.svg"
            path.write_text(builder(theme), encoding="utf-8")
            print(f"wrote {path}")


if __name__ == "__main__":
    main()
