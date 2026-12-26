"""b03 四阶段推荐最小链路：多路召回 → 粗排 → 精排（LR/FM）→ 重排。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
所有统计只用 train 天（前 9 天），val 天（后 5 天）只用来算指标，避免时间泄漏。
"""

from __future__ import annotations

from typing import Any, Sequence

from data import DemoData, generate
from metrics import candidate_hit_rate, compression_ratio, coverage, diversity, evaluate_ranking
from models import FM, FeatureIndexer, LogisticRegression

FIELDS = ["user_id", "item_id", "category", "price_band", "position"]
K_EVAL = 5
RECALL_PER_CHANNEL = 12
COARSE_TOP = 20
FINAL_TOP = 5
MAX_PER_CATEGORY = 2
DEFAULT_POSITION = 3


def _train_val(demo: DemoData) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    train = [row for row in demo.events if row["split"] == "train"]
    val = [row for row in demo.events if row["split"] == "val"]
    return train, val


def _relevant_by_user(val: list[dict[str, Any]]) -> dict[str, set[str]]:
    relevant: dict[str, set[str]] = {}
    for row in val:
        if int(row["clicked"]) == 1:
            relevant.setdefault(row["user_id"], set()).add(row["item_id"])
    return relevant


def _train_stats(train: list[dict[str, Any]], item_ids: Sequence[str]) -> tuple[dict[str, int], dict[str, int]]:
    clicks: dict[str, int] = {item_id: 0 for item_id in item_ids}
    exposures: dict[str, int] = {item_id: 0 for item_id in item_ids}
    for row in train:
        exposures[row["item_id"]] += 1
        clicks[row["item_id"]] += int(row["clicked"])
    return clicks, exposures


def _train_history(train: list[dict[str, Any]]) -> dict[str, set[int]]:
    history: dict[str, set[int]] = {}
    for row in train:
        if int(row["clicked"]) == 1:
            history.setdefault(row["user_id"], set()).add(int(row["category"]))
    return history


def _recall(
    users: list[dict[str, Any]],
    items: list[dict[str, Any]],
    clicks: dict[str, int],
    exposures: dict[str, int],
    train_history: dict[str, set[int]],
    channels: Sequence[str],
    fault: str | None,
) -> dict[str, list[str]]:
    candidates: dict[str, list[str]] = {}
    popularity = sorted(
        (item["item_id"] for item in items),
        key=lambda item_id: (-(clicks[item_id] / max(exposures[item_id], 1)), item_id),
    )[:RECALL_PER_CHANNEL]
    category_map: dict[int, list[str]] = {}
    for item in items:
        category_map.setdefault(item["category"], []).append(item["item_id"])
    for user in users:
        merged: list[str] = []
        if "popularity" in channels and fault != "drop_popularity":
            merged.extend(popularity)
        if "category" in channels and fault != "popularity_only":
            merged.extend(category_map.get(user["preferred_category"], []))
        if "history_category" in channels and fault != "popularity_only":
            for category in sorted(train_history.get(user["user_id"], set())):
                merged.extend(category_map.get(category, []))
        seen: set[str] = set()
        deduped: list[str] = []
        for item_id in merged:
            if item_id not in seen:
                seen.add(item_id)
                deduped.append(item_id)
        candidates[user["user_id"]] = deduped
    return candidates


def _coarse(
    candidates: dict[str, list[str]],
    users: list[dict[str, Any]],
    items_by_id: dict[str, dict[str, Any]],
    clicks: dict[str, int],
    exposures: dict[str, int],
) -> dict[str, list[str]]:
    user_by_id = {user["user_id"]: user for user in users}
    coarse: dict[str, list[str]] = {}
    for user_id, item_ids in candidates.items():
        user = user_by_id[user_id]
        ranked = sorted(
            item_ids,
            key=lambda item_id: (
                -(
                    0.6 * (clicks[item_id] / max(exposures[item_id], 1))
                    + 0.3 * float(items_by_id[item_id]["category"] == user["preferred_category"])
                    + 0.1 * float(items_by_id[item_id]["price_band"] == user["preferred_price_band"])
                    + 0.25 * float(items_by_id[item_id]["is_new"])
                )
            ),
        )
        coarse[user_id] = ranked[:COARSE_TOP]
    return coarse


def _fine_score(
    users: list[dict[str, Any]],
    candidates: dict[str, list[str]],
    items_by_id: dict[str, dict[str, Any]],
    model: LogisticRegression | FM,
    indexer: FeatureIndexer,
) -> dict[str, list[tuple[str, float]]]:
    """精排打分；候选没有真实曝光位置，统一用默认位置 3（训练用 train 天真实位置）。"""
    scored: dict[str, list[tuple[str, float]]] = {}
    for user in users:
        user_id = user["user_id"]
        probe_rows: list[dict[str, str]] = []
        probe_items: list[str] = []
        for item_id in candidates.get(user_id, []):
            item = items_by_id[item_id]
            probe_rows.append(
                {
                    "user_id": user_id,
                    "item_id": item_id,
                    "category": str(item["category"]),
                    "price_band": str(item["price_band"]),
                    "position": str(DEFAULT_POSITION),
                }
            )
            probe_items.append(item_id)
        probs = model.predict_proba(probe_rows, indexer) if probe_rows else []
        scored[user_id] = sorted(
            ((item_id, float(prob)) for item_id, prob in zip(probe_items, probs)),
            key=lambda pair: (-pair[1], pair[0]),
        )
    return scored


def _rerank(
    scored: dict[str, list[tuple[str, float]]],
    items_by_id: dict[str, dict[str, Any]],
    fault: str | None,
) -> dict[str, list[str]]:
    final: dict[str, list[str]] = {}
    for user_id, ranked in scored.items():
        picked: list[str] = []
        category_count: dict[int, int] = {}
        for item_id, _score in ranked:
            if fault == "kill_new_items" and int(items_by_id[item_id]["is_new"]) == 1:
                continue
            category = int(items_by_id[item_id]["category"])
            if category_count.get(category, 0) >= MAX_PER_CATEGORY:
                continue
            picked.append(item_id)
            category_count[category] = category_count.get(category, 0) + 1
            if len(picked) >= FINAL_TOP:
                break
        final[user_id] = picked
    return final


def _hit(
    relevant: dict[str, set[str]],
    lists: dict[str, list[str]],
) -> float | None:
    return candidate_hit_rate(relevant, lists)


def _ranking(users: list[dict[str, Any]], final: dict[str, list[str]], relevant: dict[str, set[str]]) -> dict[str, Any]:
    """Recall@K/NDCG@K 的分母是该用户全部 val 点击项（含未进入 final 的项）。

    做法：final 列表照实写成 rank 1..n 的行；不在 final 里的相关项追加在
    第 max(len(final), K_EVAL)+1 名之后——它们不进 top-K，但计入相关项总数，
    这样漏召回会被 Recall@K/NDCG@K 惩罚。MRR 只在 final 返回列表里找首个相关位置，
    未命中（或无 final 行）的用户 MRR 记 0，按全部被评估用户平均。
    """
    all_rows: list[dict[str, str]] = []
    final_rows: list[dict[str, str]] = []
    evaluated_users = 0
    final_hit_users = 0
    for user in users:
        user_id = user["user_id"]
        user_relevant = relevant.get(user_id)
        if not user_relevant:
            continue
        evaluated_users += 1
        final_items = final.get(user_id, [])
        for rank in range(1, max(len(final_items), K_EVAL) + 1):
            if rank <= len(final_items):
                item_id = final_items[rank - 1]
                row = {
                    "user_id": user_id,
                    "rank": str(rank),
                    "relevance": "1" if item_id in user_relevant else "0",
                }
                all_rows.append(row)
                final_rows.append(row)
            else:
                # 列表不足 K 条时用占位 0 补齐，保证未返回的相关项不会落进 top-K
                all_rows.append({"user_id": user_id, "rank": str(rank), "relevance": "0"})
        if any(item_id in user_relevant for item_id in final_items):
            final_hit_users += 1
        missed = sorted(user_relevant - set(final_items))
        first_missed_rank = max(len(final_items), K_EVAL) + 1
        for offset, _item_id in enumerate(missed):
            all_rows.append(
                {
                    "user_id": user_id,
                    "rank": str(first_missed_rank + offset),
                    "relevance": "1",
                }
            )
    if not all_rows:
        return {
            "recall_at_k": None,
            "mrr": None,
            "ndcg_at_k": None,
            "evaluated_users": 0,
            "final_hit_users": 0,
        }
    full_metrics = evaluate_ranking(all_rows, k=K_EVAL)["metrics"]
    final_report = evaluate_ranking(final_rows, k=K_EVAL) if final_rows else {"per_query": {}}
    per_query = final_report["per_query"]
    mrr_sum = 0.0
    for user in users:
        user_id = user["user_id"]
        if not relevant.get(user_id):
            continue
        mrr_sum += per_query.get(user_id, {}).get("mrr") or 0.0
    mrr = mrr_sum / evaluated_users
    return {
        "recall_at_k": full_metrics["recall_at_k"],
        "mrr": mrr,
        "ndcg_at_k": full_metrics["ndcg_at_k"],
        "evaluated_users": evaluated_users,
        "final_hit_users": final_hit_users,
    }


def run_chain(
    fault: str | None = None,
    *,
    model_name: str = "lr",
    seed: int | None = None,
) -> dict[str, Any]:
    """默认跑完整四阶段链路。

    fault 可注入三类故障：'drop_popularity'（去掉热度召回一路）、
    'popularity_only'（只剩热度一路）、'kill_new_items'（重排压掉冷启动商品）。
    """
    demo = generate(**({"seed": seed} if seed is not None else {}))
    train, val = _train_val(demo)
    users = demo.users
    items = demo.items
    items_by_id = {item["item_id"]: item for item in items}
    item_ids = [item["item_id"] for item in items]
    clicks, exposures = _train_stats(train, item_ids)
    relevant = _relevant_by_user(val)

    recall_lists = _recall(
        users,
        items,
        clicks,
        exposures,
        _train_history(train),
        channels=["popularity", "category", "history_category"],
        fault=fault,
    )
    coarse_lists = _coarse(recall_lists, users, items_by_id, clicks, exposures)

    train_rows = [
        {
            "user_id": row["user_id"],
            "item_id": row["item_id"],
            "category": str(row["category"]),
            "price_band": str(row["price_band"]),
            "position": str(row["position"]),
            "clicked": row["clicked"],
        }
        for row in train
    ]
    indexer = FeatureIndexer(FIELDS).fit(train_rows)
    model: LogisticRegression | FM
    if model_name == "fm":
        model = FM()
    else:
        model = LogisticRegression()
    model.fit(train_rows, indexer)
    fine_scored = _fine_score(users, coarse_lists, items_by_id, model, indexer)
    final_lists = _rerank(fine_scored, items_by_id, fault=fault)

    new_item_ids = {item["item_id"] for item in items if int(item["is_new"]) == 1}
    new_exposure = sum(1 for picked in final_lists.values() for item_id in picked if item_id in new_item_ids)
    total_slots = sum(len(picked) for picked in final_lists.values())
    ranking = _ranking(users, final_lists, relevant)
    return {
        "fault": fault,
        "model": model_name,
        "stages": {
            "recall_candidates_total": sum(len(v) for v in recall_lists.values()),
            "coarse_candidates_total": sum(len(v) for v in coarse_lists.values()),
            "fine_scored_total": sum(len(v) for v in fine_scored.values()),
            "final_slots_total": total_slots,
            "coarse_compression_ratio": compression_ratio(
                sum(len(v) for v in recall_lists.values()), sum(len(v) for v in coarse_lists.values())
            ),
        },
        "stage_hit_rate": {
            "recall": _hit(relevant, recall_lists),
            "coarse": _hit(relevant, coarse_lists),
            "final": _hit(relevant, final_lists),
        },
        "ranking": ranking,
        "coverage": coverage(final_lists, len(items)),
        "diversity": diversity(final_lists, {item["item_id"]: item["category"] for item in items}),
        "new_item_exposure": new_exposure,
        "new_item_share": (new_exposure / total_slots) if total_slots else None,
    }


if __name__ == "__main__":
    report = run_chain()
    print(
        {
            k: report[k]
            for k in ("model", "stages", "stage_hit_rate", "ranking", "coverage", "diversity", "new_item_share")
        }
    )
