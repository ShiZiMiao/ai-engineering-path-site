"""b08 合成风控夹具：账户、设备/IP、事件序列、审批/复核记录（运行时生成）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
固定内部 GEN_SEED=8101；账户 240（基线段 140 / 当前段 100）、事件 3,600；
ID 用泛化顺序编号（RU.. / RD.. / RI.. / RE.. / RC..），前缀口径是“开头连续字母 +
后续数字”的字母 token（如 RU、RD、RI、RE、RC），与已登记教学集的字母 token（如 R、U、E、F、K、
L、S、G、X、IM、C、OC、EV、PR、IP、Q、SM、FAM 等）逐 token 比对不重叠，不使用已登记教学集的 ID 前缀。
账户行为、设备共享、复核容量、风险标签与阈值只是教学假设与合成夹具参数，
不写真实公司、商品、用户或平台规则；所有读数只作本机复跑演示。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

import rules
from graph import graph_features
from sequence import sequence_features

GEN_SEED = 8101
N_BASELINE_ACCOUNTS = 140
N_CURRENT_ACCOUNTS = 100
N_EVENTS = 3600
RING_EVENTS_PER_ACCOUNT = 60
EVENT_ACTIONS = ["browse", "listing_view", "contact", "publish"]
# ID 前缀清单与已登记前缀（“开头连续字母”口径）；测试逐 token 断言不重叠。
PREFIXES = ["RU", "RD", "RI", "RE", "RC"]
REGISTERED_PREFIXES = [
    "R",
    "U",
    "E",
    "F",
    "K",
    "L",
    "S",
    "G",
    "X",
    "IM",
    "C",
    "OC",
    "EV",
    "PR",
    "IP",
    "Q",
    "SM",
    "FAM",
]
# 团伙注入：12 个账户共用一个设备与一个 IP；另有 3 对正常账户共用设备、2 对共用 IP（小分量）。
N_RING_ACCOUNTS = 12
N_NORMAL_DEVICE_PAIRS = 3
N_NORMAL_IP_PAIRS = 2
RING_DEVICE = "RD0001"
RING_IP = "RI0001"
# 复核容量与代价（教学假设，不是平台规则）：
# 每天只能人工复核 top-K；漏掉一个正例（该复核没复核）代价 5.0，误报（复核了正常账户）代价 1.0。
REVIEW_CAPACITY_K = 10
COST_FALSE_NEGATIVE = 5.0
COST_FALSE_POSITIVE = 1.0
REJECT_RATE_NEW = 0.55
REJECT_RATE_OLD = 0.08
# 风险偏好：新账户或历史事件很少的账户更容易被拒（教学构造的“历史审批偏差”）。
NEW_ACCOUNT_PRIOR_EVENTS = 12
# 基线段/当前段的账户构成（教学构造的漂移：当前段新账户更多，is_new 的 PSI 会升高）。
BASELINE_NEW_PROB = 0.20
CURRENT_NEW_PROB = 0.70
# 决策前特征清单（含关系图、序列与规则分）；不含标签与后验字段。
FEATURE_NAMES = [
    "account_age_days",
    "is_new",
    "prior_events",
    "device_share",
    "ip_share",
    "degree",
    "cc_size",
    "shared_neighbors",
    "events_10m",
    "burst_ratio",
    "action_switch_ratio",
    "rule_score",
]


def leading_token(value: str) -> str:
    """ID 前缀按开头连续字母判定：RU001 -> RU、R001 -> R、IM001 -> IM。"""
    token = ""
    for char in str(value):
        if char.isalpha():
            token += char
        else:
            break
    return token


def prefixes_ok(ids: list[str]) -> bool:
    """所有 ID 的前缀都必须是本夹具的 RU/RD/RI/RE/RC，且不与已登记前缀逐 token 重叠。"""
    tokens = {leading_token(value) for value in ids}
    return tokens == set(PREFIXES) and not (tokens & set(REGISTERED_PREFIXES))


def _account_id(index: int) -> str:
    return f"RU{index + 1:04d}"


def is_new_like(account: dict[str, Any]) -> bool:
    """教学构造的“历史审批偏差”：新账户或历史事件很少的账户更容易被拒（不是平台规则）。"""
    return int(account["is_new"]) == 1 or int(account["prior_events"]) < NEW_ACCOUNT_PRIOR_EVENTS


@dataclass(frozen=True)
class RiskFixture:
    accounts: list[dict[str, Any]]
    baseline_accounts: list[dict[str, Any]]
    current_accounts: list[dict[str, Any]]
    events: list[dict[str, Any]]
    review_records: list[dict[str, Any]]
    hidden_review_labels: dict[str, int]
    hidden_ring_accounts: set[str]
    hidden_synthetic_accounts: set[str]
    graph_features: dict[str, dict[str, float]]
    sequence_features: dict[str, dict[str, float]]
    features: dict[str, dict[str, float]]
    seed: int = GEN_SEED


def _device_ip_assignments(rng: np.random.Generator, n_accounts: int) -> tuple[list[str], list[str], set[str]]:
    """团伙 12 个账户共用 RD0001/RI0001；正常账户各自独立，另留 3 对共设备、2 对共 IP。"""
    ring_indices = sorted(rng.choice(n_accounts, size=N_RING_ACCOUNTS, replace=False).tolist())
    ring_accounts = {_account_id(index) for index in ring_indices}
    devices = [f"RD{index + 1001:04d}" for index in range(n_accounts)]
    ips = [f"RI{index + 1001:04d}" for index in range(n_accounts)]
    for index in ring_indices:
        devices[index] = RING_DEVICE
        ips[index] = RING_IP
    normal_indices = [index for index in range(n_accounts) if _account_id(index) not in ring_accounts]
    for pair_index in range(N_NORMAL_DEVICE_PAIRS):
        left = normal_indices[2 * pair_index]
        right = normal_indices[2 * pair_index + 1]
        devices[right] = devices[left]
    for pair_index in range(N_NORMAL_IP_PAIRS):
        left = normal_indices[2 * N_NORMAL_DEVICE_PAIRS + 2 * pair_index]
        right = normal_indices[2 * N_NORMAL_DEVICE_PAIRS + 2 * pair_index + 1]
        ips[right] = ips[left]
    return devices, ips, ring_accounts


def generate(seed: int = GEN_SEED) -> RiskFixture:
    """运行时生成；同一 seed 两次生成完全一致；不落盘。"""
    rng = np.random.default_rng(seed)
    n_accounts = N_BASELINE_ACCOUNTS + N_CURRENT_ACCOUNTS
    devices, ips, ring_accounts = _device_ip_assignments(rng, n_accounts)
    ring_indices = [index for index in range(n_accounts) if _account_id(index) in ring_accounts]

    accounts: list[dict[str, Any]] = []
    for index in range(n_accounts):
        segment = "baseline" if index < N_BASELINE_ACCOUNTS else "current"
        new_prob = BASELINE_NEW_PROB if segment == "baseline" else CURRENT_NEW_PROB
        is_new = int(rng.random() < new_prob)
        if is_new:
            prior_events = int(rng.integers(0, NEW_ACCOUNT_PRIOR_EVENTS))
        else:
            # 老账户多数 ≥12，但留一部分 <12，避免 prior_events 与 is_new 变成严格互补的二值列
            prior_events = int(rng.integers(5, 60))
        accounts.append(
            {
                "account_id": _account_id(index),
                "device_id": devices[index],
                "ip_id": ips[index],
                "split": ["train", "train", "train", "val", "test"][index % 5],
                "segment": segment,
                "account_age_days": int(rng.integers(1, 300)) if is_new else int(rng.integers(300, 1200)),
                "is_new": is_new,
                "listing_category": ["电子", "家居", "运动", "图书"][int(rng.integers(0, 4))],
                "prior_events": prior_events,
            }
        )

    # 事件：团伙账户各 60 条，全部集中在 [0, 30] 教学分钟内、动作单一；其余事件随机分给正常账户。
    events: list[dict[str, Any]] = []
    event_index = 0
    for index in ring_indices:
        account = accounts[index]
        for _ in range(RING_EVENTS_PER_ACCOUNT):
            event_index += 1
            events.append(
                {
                    "event_id": f"RE{event_index:06d}",
                    "account_id": str(account["account_id"]),
                    "timestamp_min": round(float(rng.uniform(0, 30.0)), 3),
                    "segment": account["segment"],
                    "action": "listing_view",
                    "source": "app" if rng.random() < 0.6 else "web",
                    "device_id": devices[index],
                    "ip_id": ips[index],
                }
            )
    normal_indices = [index for index in range(n_accounts) if _account_id(index) not in ring_accounts]
    remaining = N_EVENTS - event_index
    for _ in range(remaining):
        owner = int(rng.choice(normal_indices))
        account = accounts[owner]
        event_index += 1
        events.append(
            {
                "event_id": f"RE{event_index:06d}",
                "account_id": str(account["account_id"]),
                "timestamp_min": round(float(rng.uniform(0, 720.0)), 3),
                "segment": account["segment"],
                "action": EVENT_ACTIONS[int(rng.integers(0, len(EVENT_ACTIONS)))],
                "source": "app" if rng.random() < 0.6 else "web",
                "device_id": devices[owner],
                "ip_id": ips[owner],
            }
        )

    # 教学正例 = 12 个团伙账户（train 10、val 1、test 1，保证 val/test 正例率仍落在 1%–5%）
    # + 2 个非团伙新账户（放 train，作为“新账户”正例对照）。隐藏标签只用于构造检查，不进特征。
    ring_sorted = sorted(ring_accounts)
    extra_new: list[str] = []
    for account in accounts:
        if len(extra_new) >= 2:
            break
        if str(account["account_id"]) not in ring_accounts and int(account["is_new"]) == 1:
            extra_new.append(str(account["account_id"]))
    hidden_synthetic = set(ring_sorted) | set(extra_new)
    for offset, account_id in enumerate(ring_sorted):
        if offset < len(ring_sorted) - 2:
            split = "train"
        elif offset == len(ring_sorted) - 2:
            split = "val"
        else:
            split = "test"
        for account in accounts:
            if str(account["account_id"]) == account_id:
                account["split"] = split
    for account_id in extra_new:
        for account in accounts:
            if str(account["account_id"]) == account_id:
                account["split"] = "train"

    review_records: list[dict[str, Any]] = []
    for index, account in enumerate(accounts):
        account_id = str(account["account_id"])
        is_labeled = account_id in hidden_synthetic
        if is_new_like(account) and not is_labeled:
            approved = int(rng.random() >= REJECT_RATE_NEW)
        else:
            approved = int(rng.random() >= REJECT_RATE_OLD)
        if is_labeled:
            approved = 1
        flag = (1 if is_labeled else 0) if approved == 1 else -1
        review_records.append(
            {
                "record_id": f"RC{index + 1:04d}",
                "account_id": account_id,
                "segment": account["segment"],
                "approved": approved,
                "review_flag": flag,
                "review_time_min": round(float(rng.uniform(0, 720.0)), 3),
            }
        )

    graph_feats = graph_features(accounts)
    sequence_feats = sequence_features(events)
    rule_outputs = {row["account_id"]: row for row in rules.apply_rules(accounts, graph_feats, sequence_feats)}
    for account in accounts:
        account_id = str(account["account_id"])
        account["events_10m"] = float(sequence_feats.get(account_id, {}).get("events_10m", 0.0))
    features: dict[str, dict[str, float]] = {}
    for account in accounts:
        account_id = str(account["account_id"])
        graph = graph_feats.get(account_id, {})
        sequence = sequence_feats.get(account_id, {})
        features[account_id] = {
            "account_age_days": float(account["account_age_days"]),
            "is_new": float(account["is_new"]),
            "prior_events": float(account["prior_events"]),
            "device_share": float(graph.get("device_share", 1.0)),
            "ip_share": float(graph.get("ip_share", 1.0)),
            "degree": float(graph.get("degree", 0.0)),
            "cc_size": float(graph.get("cc_size", 1.0)),
            "shared_neighbors": float(graph.get("shared_neighbors", 0.0)),
            "events_10m": float(sequence.get("events_10m", 0.0)),
            "burst_ratio": float(sequence.get("burst_ratio", 1.0)),
            "action_switch_ratio": float(sequence.get("action_switch_ratio", 0.0)),
            "rule_score": float(rule_outputs.get(account_id, {}).get("rule_score", 0.0)),
        }
    baseline_accounts = [account for account in accounts if account["segment"] == "baseline"]
    current_accounts = [account for account in accounts if account["segment"] == "current"]
    hidden_review_labels = {
        str(record["account_id"]): int(record["review_flag"])
        for record in review_records
        if int(record["review_flag"]) in (0, 1)
    }
    return RiskFixture(
        accounts=accounts,
        baseline_accounts=baseline_accounts,
        current_accounts=current_accounts,
        events=events,
        review_records=review_records,
        hidden_review_labels=hidden_review_labels,
        hidden_ring_accounts=ring_accounts,
        hidden_synthetic_accounts=hidden_synthetic,
        graph_features=graph_feats,
        sequence_features=sequence_feats,
        features=features,
        seed=seed,
    )
