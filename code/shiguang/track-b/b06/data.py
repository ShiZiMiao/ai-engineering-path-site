"""b06 合成搜索夹具：文档、查询、分级相关性标签与曝光-点击日志（运行时生成）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
固定内部 seed=6101；文档/查询各几十、曝光事件数百级；
ID 用泛化顺序编号（MQ.. / MD.. / ME..），不使用已登记教学集的 ID 前缀。
文档与查询只围绕二手集市常见的键盘/充电器/耳机等类目构造，不写真实商品、
公司、价格或平台数据事实；所有读数只作本机复跑演示。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

GEN_SEED = 6101
N_DOCS_PER_TOPIC = 4
TOPICS: list[tuple[str, list[str]]] = [
    ("机械键盘", ["青轴", "红轴", "茶轴", "机械键盘"]),
    ("键盘膜", ["通用", "硅胶", "键盘膜", "防尘"]),
    ("充电器", ["快充", "原装", "苹果", "数据线"]),
    ("鼠标", ["无线", "静音", "游戏", "鼠标"]),
    ("耳机", ["蓝牙", "降噪", "入耳", "耳机"]),
    ("手机壳", ["透明", "防摔", "苹果", "手机壳"]),
    ("显示器", ["二手", "高刷", "显示器", "支架"]),
    ("硬盘", ["固态", "移动", "硬盘", "存储"]),
    ("数据线", ["快充", "编织", "数据线", "苹果"]),
    ("摄像头", ["高清", "外置", "摄像头", "直播"]),
]
CONDITIONS = ["九成新", "全新", "成色一般"]
# 分级相关性口径：2 = 同主题且成色匹配；1 = 同主题但成色不匹配；0 = 其他主题。
# 不设“跨主题相关配件”评分（如机械键盘与键盘膜互不相关），与正文“搜机械键盘不该出键盘膜”一致。
# 合成查询模板：raw 文本里故意混入错别字/英文别名，检验查询理解与同义词扩展。
QUERY_TEMPLATES: list[dict[str, Any]] = [
    {"topic": "机械键盘", "condition": "九成新", "template": "{cond} 机械键盘 {attr}"},
    {"topic": "机械键盘", "condition": "", "template": "机戒键盘 {attr}"},
    {"topic": "键盘膜", "condition": "", "template": "{topic} {attr}"},
    {"topic": "充电器", "condition": "全新", "template": "苹果 冲电器 {attr}"},
    {"topic": "充电器", "condition": "", "template": "iphone 充电器 {attr}"},
    {"topic": "鼠标", "condition": "九成新", "template": "{cond} 无线 鼠标"},
    {"topic": "耳机", "condition": "", "template": "蓝牙 降噪 耳机"},
    {"topic": "手机壳", "condition": "全新", "template": "{topic} {attr} 防摔"},
    {"topic": "显示器", "condition": "", "template": "二手 高刷 显示器"},
    {"topic": "硬盘", "condition": "", "template": "固态 移动 硬盘"},
    {"topic": "数据线", "condition": "", "template": "快充 编织 数据线"},
    {"topic": "摄像头", "condition": "", "template": "高清 外置 摄像头 直播"},
    {"topic": "机械键盘", "condition": "全新", "template": "{cond} 机械键盘 {attr}"},
    {"topic": "机械键盘", "condition": "", "template": "打字 键盘 {attr}"},
    {"topic": "键盘膜", "condition": "", "template": "机械键盘 防尘 键盘膜"},
    {"topic": "充电器", "condition": "", "template": "苹国 充电器 快充"},
    {"topic": "鼠标", "condition": "", "template": "静音 游戏 鼠标"},
    {"topic": "耳机", "condition": "", "template": "入耳 蓝牙 耳机"},
    {"topic": "手机壳", "condition": "", "template": "透明 手机壳"},
    {"topic": "显示器", "condition": "", "template": "显示器 支架"},
    {"topic": "硬盘", "condition": "", "template": "移动 硬盘 存储"},
    {"topic": "数据线", "condition": "", "template": "iphone 数据线 快充"},
    {"topic": "摄像头", "condition": "", "template": "外置 摄像头 高清"},
    {"topic": "机械键盘", "condition": "成色一般", "template": "{cond} 机械键盘 {attr}"},
    {"topic": "键盘膜", "condition": "", "template": "硅胶 通用 键盘膜"},
    {"topic": "充电器", "condition": "九成新", "template": "{cond} 原装 充电器"},
    {"topic": "鼠标", "condition": "", "template": "无线 鼠标 静音"},
    {"topic": "耳机", "condition": "", "template": "降噪 耳机 蓝牙"},
    {"topic": "手机壳", "condition": "", "template": "防摔 手机壳 透明"},
    {"topic": "显示器", "condition": "", "template": "二手 显示器 高刷"},
]
N_TRAIN_QUERIES = 20
N_EXPOSURES_PER_QUERY = 10
CLICK_BASE = 0.03
CLICK_QUALITY_SLOPE = 0.12
CLICK_TOKEN_MATCH = 0.06
EXAMINE_DECAY = 0.85


@dataclass(frozen=True)
class SearchData:
    """合成搜索夹具：文档、查询、分级相关性标签与曝光-点击日志。"""

    docs: list[dict[str, Any]]
    queries: list[dict[str, Any]]
    relevance: dict[tuple[str, str], int]
    click_log: list[dict[str, Any]]


def _build_docs() -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    doc_idx = 0
    for topic_idx, (topic, attrs) in enumerate(TOPICS):
        for j in range(N_DOCS_PER_TOPIC):
            condition = CONDITIONS[(topic_idx + j) % len(CONDITIONS)]
            attr = attrs[j % len(attrs)]
            extra_attr = attrs[(j + 1) % len(attrs)]
            title = f"{condition} {topic} {attr}"
            description = f"{topic} {attr} {extra_attr} 二手交易 成色{condition}"
            if topic in {"充电器", "数据线", "手机壳"} and j % 2 == 0:
                description += " 适用苹果 iphone"
            doc_idx += 1
            docs.append(
                {
                    "doc_id": f"MD{doc_idx:03d}",
                    "title": title,
                    "description": description,
                    "topic": topic,
                    "condition": condition,
                    "topic_idx": topic_idx,
                }
            )
    return docs


def _build_queries() -> list[dict[str, Any]]:
    queries: list[dict[str, Any]] = []
    for q_idx, spec in enumerate(QUERY_TEMPLATES, start=1):
        topic = spec["topic"]
        attrs = dict(TOPICS)[topic]
        attr = attrs[(q_idx - 1) % len(attrs)]
        condition = spec["condition"]
        raw = spec["template"].format(topic=topic, cond=condition, attr=attr)
        queries.append(
            {
                "query_id": f"MQ{q_idx:03d}",
                "raw": raw.strip(),
                "topic": topic,
                "condition": condition,
                "split": "train" if q_idx <= N_TRAIN_QUERIES else "eval",
            }
        )
    return queries


def _relevance(query: dict[str, Any], doc: dict[str, Any]) -> int:
    """分级相关性标签：2=同主题且成色匹配；1=同主题但成色不匹配；0=其他主题。"""
    if doc["topic"] == query["topic"]:
        if not query["condition"] or doc["condition"] == query["condition"]:
            return 2
        return 1
    return 0


def _weak_match(query_text: str, doc: dict[str, Any]) -> float:
    """用于曝光/点击的弱匹配信号：按字符二元组重合计算，生成时不读取评估用 relevance 标签。

    它模拟“线上排序器只看到查询字面与文档文本”的信息，不读取 relevance；
    只用来决定曝光顺序与（叠加 quality 后的）点击倾向，不进入 LTR 特征。
    注意：不读取标签不等同于统计独立，点击与相关性口径不同、仍可能相关。
    """
    query = str(query_text).lower()
    text = f"{doc.get('title', '')} {doc.get('description', '')}".lower()
    q_terms = {query[i : i + 2] for i in range(len(query) - 1) if query[i : i + 2].strip()}
    d_terms = {text[i : i + 2] for i in range(len(text) - 1)}
    if not q_terms:
        return 0.0
    return len(q_terms & d_terms) / len(q_terms)


def generate(seed: int = GEN_SEED) -> SearchData:
    """运行时生成合成搜索夹具；同一 seed 两次生成完全一致，不落盘。"""
    rng = np.random.default_rng(seed)
    docs = _build_docs()
    quality = np.round(rng.normal(0.0, 0.6, len(docs)), 4)
    raw_pop = rng.lognormal(0.0, 0.7, len(docs))
    popularity = np.round(raw_pop / raw_pop.sum(), 6)
    for idx, doc in enumerate(docs):
        doc["quality"] = float(quality[idx])
        doc["popularity"] = float(popularity[idx])
    queries = _build_queries()

    relevance: dict[tuple[str, str], int] = {}
    for query in queries:
        for doc in docs:
            relevance[(query["query_id"], doc["doc_id"])] = _relevance(query, doc)

    # 曝光-点击日志：只由查询字面弱匹配、文档 quality 与随机噪声生成，不读取 relevance；
    # 位置越靠前越容易被看到/点击（位置偏差）。relevance 只留给评估。
    click_log: list[dict[str, Any]] = []
    exposure_idx = 0
    for query in queries:
        qid = query["query_id"]
        weak = {doc["doc_id"]: _weak_match(query["raw"], doc) + 0.1 * float(doc["quality"]) for doc in docs}
        noisy = {doc_id: score + float(rng.normal(0.0, 0.5)) for doc_id, score in weak.items()}
        scored = sorted(docs, key=lambda doc: (-noisy[doc["doc_id"]], doc["doc_id"]))
        exposed = scored[:N_EXPOSURES_PER_QUERY]
        for position, doc in enumerate(exposed, start=1):
            examine_prob = EXAMINE_DECAY ** (position - 1)
            examined = bool(rng.random() < examine_prob)
            quality_bonus = max(float(doc["quality"]), 0.0) * CLICK_QUALITY_SLOPE
            match_bonus = CLICK_TOKEN_MATCH if _weak_match(query["raw"], doc) >= 0.2 else 0.0
            click_prob = min(CLICK_BASE + quality_bonus + match_bonus, 0.95)
            clicked = 1 if examined and rng.random() < click_prob else 0
            exposure_idx += 1
            click_log.append(
                {
                    "exposure_id": f"ME{exposure_idx:06d}",
                    "query_id": qid,
                    "doc_id": doc["doc_id"],
                    "position": position,
                    "examined": int(examined),
                    "clicked": clicked,
                }
            )
    return SearchData(docs=docs, queries=queries, relevance=relevance, click_log=click_log)


def split_queries(queries: list[dict[str, Any]], split: str) -> list[dict[str, Any]]:
    """按 split 取查询子集（train / eval）；query_id 不交，但同主题/近重复，不能当泛化评估。"""
    return [query for query in queries if query["split"] == split]
