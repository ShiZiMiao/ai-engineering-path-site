"""SQLite 存储（Python 标准库 sqlite3）：A2 的 L1/L2 默认且唯一跑通的存储。

存 `documents / chunks / chunk_vectors`；稀疏路用 FTS5 做候选筛选（不可用时自动回退
到纯 Python 全量扫描），BM25 打分在 `retrieve.py` 用同一公式计算，所以 FTS5 与回退
两条路径的排序与分数口径一致。
向量检索用暴力余弦（`chunk_vectors` 里的 256 维向量）；sqlite-vec / Chroma 只是统一
接口上的可替换向量索引适配层，见文件末尾 `SqliteVecStore` / `ChromaStore`：
缺依赖时 `available()` 返回 False，不影响 L1/L2；标“需安装、未验证”。
生产路线（SQLAlchemy + PostgreSQL/pgvector）只在 README 与正文地图，不在这里实现。
"""

from __future__ import annotations

import array
import sqlite3
from chunk import Chunk
from dataclasses import dataclass
from pathlib import Path

from embed import tokenize

DEFAULT_DB_PATH = Path(__file__).with_name("data") / "rag.sqlite3"


@dataclass(frozen=True)
class StoredChunk:
    chunk_id: str
    doc_id: str
    doc_type: str
    strategy: str
    text: str
    start: int
    end: int


def sqlite_version() -> str:
    return sqlite3.sqlite_version


def fts5_available() -> bool:
    """探测本机 sqlite3 是否带 FTS5 编译选项。"""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE VIRTUAL TABLE probe USING fts5(x)")
        conn.execute("DROP TABLE probe")
        return True
    except sqlite3.OperationalError:
        return False
    finally:
        conn.close()


class SQLiteStore:
    """统一存储接口。`use_fts=False` 可强制走纯 Python BM25 回退路径（测试用）。"""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH, use_fts: bool | None = None) -> None:
        self.db_path = Path(db_path)
        if str(db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self.conn = sqlite3.connect(self.db_path)
        else:
            self.conn = sqlite3.connect(":memory:")
        self.use_fts = fts5_available() if use_fts is None else use_fts
        self._has_fts_table = False
        self._create_schema()

    def close(self) -> None:
        self.conn.close()

    @property
    def fts_active(self) -> bool:
        """是否真的在用 FTS5 表（探测可用且表创建成功）。"""
        return self.use_fts and self._has_fts_table

    def _create_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id TEXT PRIMARY KEY,
                doc_id TEXT NOT NULL,
                doc_type TEXT NOT NULL,
                strategy TEXT NOT NULL,
                text TEXT NOT NULL,
                start INTEGER NOT NULL,
                end INTEGER NOT NULL,
                vector BLOB NOT NULL
            );
            CREATE TABLE IF NOT EXISTS index_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        if self.use_fts:
            try:
                cur.execute(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts
                    USING fts5(chunk_id UNINDEXED, tokens)
                    """
                )
                self._has_fts_table = True
            except sqlite3.OperationalError:
                self.use_fts = False
        self.conn.commit()

    def rebuild(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        """清空并重建索引（离线、可重复）。"""
        if len(chunks) != len(vectors):
            raise ValueError("chunks 与 vectors 数量不一致")
        cur = self.conn.cursor()
        cur.execute("DELETE FROM chunks")
        if self._has_fts_table:
            cur.execute("DELETE FROM chunks_fts")
        for chunk, vector in zip(chunks, vectors, strict=True):
            cur.execute(
                """
                INSERT INTO chunks(chunk_id, doc_id, doc_type, strategy, text, start, end, vector)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chunk["chunk_id"],
                    chunk["doc_id"],
                    chunk["doc_type"],
                    chunk["strategy"],
                    chunk["text"],
                    chunk["start"],
                    chunk["end"],
                    _pack_vector(vector),
                ),
            )
            if self._has_fts_table:
                cur.execute(
                    "INSERT INTO chunks_fts(chunk_id, tokens) VALUES (?, ?)",
                    (chunk["chunk_id"], " ".join(_tokens_for_fts(chunk["text"]))),
                )
        cur.execute(
            "INSERT OR REPLACE INTO index_meta(key, value) VALUES ('chunk_count', ?)",
            (str(len(chunks)),),
        )
        self.conn.commit()

    def all_chunks(self) -> list[StoredChunk]:
        rows = self.conn.execute(
            "SELECT chunk_id, doc_id, doc_type, strategy, text, start, end FROM chunks ORDER BY chunk_id"
        ).fetchall()
        return [StoredChunk(*row) for row in rows]

    def chunk_count(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) FROM chunks").fetchone()
        return int(row[0])

    def vectors(self) -> dict[str, list[float]]:
        rows = self.conn.execute("SELECT chunk_id, vector FROM chunks").fetchall()
        return {chunk_id: _unpack_vector(blob) for chunk_id, blob in rows}

    def candidate_ids(self, query_tokens: list[str]) -> set[str] | None:
        """稀疏候选：FTS5 命中任何查询词的 chunk；无 FTS 表时返回 None（全量扫描）。"""
        if not self._has_fts_table:
            return None
        terms = [token for token in query_tokens if token.strip()]
        if not terms:
            return set()
        match_expr = " OR ".join(f'"{term}"' for term in terms)
        try:
            rows = self.conn.execute(
                "SELECT chunk_id FROM chunks_fts WHERE chunks_fts MATCH ?", (match_expr,)
            ).fetchall()
        except sqlite3.OperationalError:
            return None
        return {row[0] for row in rows}


def _tokens_for_fts(text: str) -> list[str]:
    return tokenize(text)


def _pack_vector(vector: list[float]) -> bytes:
    return array.array("d", vector).tobytes()


def _unpack_vector(blob: bytes) -> list[float]:
    values = array.array("d")
    values.frombytes(blob)
    return list(values)


class VectorIndexAdapter:
    """可替换向量索引的 L3 适配层基类：缺依赖时优雅跳过，标“需安装、未验证”。"""

    name = "adapter"
    install_hint = ""

    def available(self) -> bool:
        return False

    def note(self) -> str:
        return f"{self.name} 未安装：跳过（需安装、未验证）。{self.install_hint}".strip()


class SqliteVecStore(VectorIndexAdapter):
    """L3：sqlite-vec 向量索引适配层（需安装 sqlite-vec；L1/L2 不依赖）。"""

    name = "sqlite-vec"
    install_hint = "pip install sqlite-vec（L3 选做，未验证）"

    def available(self) -> bool:
        try:
            import sqlite_vec  # type: ignore[import-not-found]  # noqa: F401
        except ImportError:
            return False
        return True


class ChromaStore(VectorIndexAdapter):
    """L3：Chroma 向量索引适配层（需安装 chromadb；L1/L2 不依赖）。"""

    name = "chroma"
    install_hint = "pip install chromadb（L3 选做，未验证）"

    def available(self) -> bool:
        try:
            import chromadb  # type: ignore[import-not-found]  # noqa: F401
        except ImportError:
            return False
        return True


def adapter_status() -> list[str]:
    """返回两个 L3 适配层的可用状态（用于 `ask` / README 提示，不阻塞 L1/L2）。"""
    return [
        adapter.note() if not adapter.available() else f"{adapter.name} 已安装"
        for adapter in (SqliteVecStore(), ChromaStore())
    ]
