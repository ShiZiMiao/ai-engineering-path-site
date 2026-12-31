"""A3 检查点：用标准库 sqlite3 单文件保存/加载工作流状态。

检查点文件由运行期生成（默认 data/checkpoints.sqlite3，已进 .gitignore）；
检查点表与 State 字段是代码实现设计，不是案例数据 schema，不登记案例圣经。
"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from schemas import AgentState


class CheckpointStore:
    def __init__(self, db_path: str | Path) -> None:
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS checkpoints (
                checkpoint_id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT NOT NULL,
                node TEXT NOT NULL,
                status TEXT NOT NULL,
                state_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def save(self, node: str, state: AgentState) -> int:
        created = datetime.now(UTC).isoformat(timespec="seconds")
        cursor = self.conn.execute(
            "INSERT INTO checkpoints (thread_id, node, status, state_json, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                state.thread_id,
                node,
                state.status,
                json.dumps(state.model_dump(), ensure_ascii=False, sort_keys=True),
                created,
            ),
        )
        self.conn.commit()
        return int(cursor.lastrowid)

    def latest(self, thread_id: str) -> tuple[int, str, AgentState] | None:
        row = self.conn.execute(
            "SELECT checkpoint_id, node, state_json FROM checkpoints "
            "WHERE thread_id = ? ORDER BY checkpoint_id DESC LIMIT 1",
            (thread_id,),
        ).fetchone()
        if row is None:
            return None
        return int(row[0]), str(row[1]), AgentState.model_validate_json(row[2])

    def list_threads(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT thread_id, MAX(checkpoint_id) AS last_id FROM checkpoints "
            "GROUP BY thread_id ORDER BY last_id DESC"
        ).fetchall()
        return [str(row[0]) for row in rows]

    def close(self) -> None:
        self.conn.close()
