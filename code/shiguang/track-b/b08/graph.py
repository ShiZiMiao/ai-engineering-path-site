"""b08 关系图信号：账户-设备/IP 关系图的连通分量、度数、共同邻居与团伙打分。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
只用关系图上的结构特征（并查集/连通分量、度数、共同邻居），
不引入图数据库、图神经网络或 NetworkX；共享设备/IP 不等于团伙，团伙分只作复核参考。
`shared_neighbors` 指某个账户与它的任一邻居共同拥有的邻居数的最大值（真正的共同邻居），
不是“同设备且同 IP 的同址账户数”。
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any


def connected_components(accounts: list[dict[str, Any]]) -> list[list[str]]:
    """账户-设备/IP 二部关系图上的连通分量：共享设备或共享 IP 的账户连在一起。"""
    ids = [str(account["account_id"]) for account in accounts]
    parent = {account_id: account_id for account_id in ids}

    def find(node: str) -> str:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(left: str, right: str) -> None:
        root_left = find(left)
        root_right = find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    by_device: dict[str, list[str]] = defaultdict(list)
    by_ip: dict[str, list[str]] = defaultdict(list)
    for account in accounts:
        by_device[str(account["device_id"])].append(str(account["account_id"]))
        by_ip[str(account["ip_id"])].append(str(account["account_id"]))
    for groups in (by_device, by_ip):
        for members in groups.values():
            first = members[0]
            for other in members[1:]:
                union(first, other)
    grouped: dict[str, list[str]] = defaultdict(list)
    for account_id in ids:
        grouped[find(account_id)].append(account_id)
    return sorted((sorted(members) for members in grouped.values()), key=lambda members: (-len(members), members[0]))


def _adjacency(accounts: list[dict[str, Any]]) -> dict[str, set[str]]:
    """账户图：共享设备或共享 IP 的两个账户之间连一条边。"""
    by_device: dict[str, list[str]] = defaultdict(list)
    by_ip: dict[str, list[str]] = defaultdict(list)
    for account in accounts:
        by_device[str(account["device_id"])].append(str(account["account_id"]))
        by_ip[str(account["ip_id"])].append(str(account["account_id"]))
    adjacency: dict[str, set[str]] = {str(account["account_id"]): set() for account in accounts}
    for groups in (by_device, by_ip):
        for members in groups.values():
            for left in members:
                for right in members:
                    if left != right:
                        adjacency[left].add(right)
    return adjacency


def graph_features(accounts: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    """每个账户的关系特征：同设备账户数、同 IP 账户数、度数、连通分量规模、共同邻居最大值。"""
    device_counts = Counter(str(account["device_id"]) for account in accounts)
    ip_counts = Counter(str(account["ip_id"]) for account in accounts)
    components = connected_components(accounts)
    component_size: dict[str, int] = {}
    for members in components:
        for account_id in members:
            component_size[account_id] = len(members)
    adjacency = _adjacency(accounts)
    features: dict[str, dict[str, float]] = {}
    for account in accounts:
        account_id = str(account["account_id"])
        device_id = str(account["device_id"])
        ip_id = str(account["ip_id"])
        neighbors = adjacency[account_id]
        common = max(
            (len(neighbors & adjacency[other]) for other in neighbors),
            default=0,
        )
        features[account_id] = {
            "device_share": float(device_counts[device_id]),
            "ip_share": float(ip_counts[ip_id]),
            "degree": float(len(neighbors)),
            "cc_size": float(component_size[account_id]),
            "shared_neighbors": float(common),
        }
    return features


def ring_score(feature_row: dict[str, float]) -> float:
    """团伙关系分（0–1 教学归一化）：设备共享、共同邻居与连通规模越大越高。

    公式：0.35*min((device_share-1)/3,1) + 0.4*min(shared_neighbors/3,1) + 0.25*min((cc_size-1)/5,1)。
    """
    device_part = min(max(float(feature_row.get("device_share", 1.0)) - 1.0, 0.0) / 3.0, 1.0)
    neighbor_part = min(float(feature_row.get("shared_neighbors", 0.0)) / 3.0, 1.0)
    comp_part = min(max(float(feature_row.get("cc_size", 1.0)) - 1.0, 0.0) / 5.0, 1.0)
    return round(0.35 * device_part + 0.4 * neighbor_part + 0.25 * comp_part, 6)
