"""
Token edges — Record and discover token relationships.

After each prompt completes, record which tokens fired in sequence.
This builds a relationship graph showing which tokens commonly appear together.

Example:
  User: "5 plus 3 times 2"
  Execution: plus → times
  Records: plus ──follows→ times (weight 1)

Over time, "plus ──follows→ times" builds weight, showing this is a common sequence.
Users can query edges to discover: "What usually follows 'times'?" → "divide, plus, minus"
"""

import sqlite3
from pathlib import Path
from typing import Optional, List


def get_db_path() -> Path:
    """Get path to token registry database."""
    from src.config.settings import REGISTRY_DB
    return Path(REGISTRY_DB)


def record_token_sequence(token_sequence: List[str]) -> int:
    """Record which tokens appeared in sequence.

    After each prompt, the iteration chain shows which tokens fired in order.
    For each consecutive pair (a, b), record that b followed a.

    Args:
        token_sequence: List of token names in execution order

    Returns:
        Count of edges recorded (updated or inserted)

    Example:
        record_token_sequence(['plus', 'times', 'divide'])
        Records:
          plus ──follows→ times (weight++)
          times ──follows→ divide (weight++)
    """
    if len(token_sequence) < 2:
        return 0

    db_path = get_db_path()
    if not db_path.exists():
        return 0

    recorded = 0

    try:
        conn = sqlite3.connect(str(db_path))
        conn.execute("PRAGMA foreign_keys = ON")
        cur = conn.cursor()

        # For each consecutive pair, record the edge
        for i in range(len(token_sequence) - 1):
            from_token = token_sequence[i]
            to_token = token_sequence[i + 1]

            # INSERT OR UPDATE: increment weight on conflict
            cur.execute("""
                INSERT INTO token_edges (from_token, to_token, edge_type, weight)
                VALUES (?, ?, 'follows', 1)
                ON CONFLICT(from_token, to_token, edge_type) DO UPDATE SET
                    weight = weight + 1,
                    last_seen = CURRENT_TIMESTAMP
            """, (from_token, to_token))

            recorded += 1

        conn.commit()
        conn.close()

    except sqlite3.IntegrityError:
        # Foreign key constraint: token doesn't exist (was deleted)
        pass
    except Exception:
        pass

    return recorded


def get_edges_for_token(token_name: str) -> List[dict]:
    """Get all edges where token_name is the source.

    Used by: "list-edges <token>" REPL command

    Returns list of edges showing what tokens follow this one, sorted by weight.

    Args:
        token_name: Token to look up edges for

    Returns:
        List of dicts with: {from_token, to_token, edge_type, weight, last_seen}

    Example:
        get_edges_for_token('add')
        Returns: [
            {'from_token': 'add', 'to_token': 'multiply', 'edge_type': 'follows', 'weight': 15, ...},
            {'from_token': 'add', 'to_token': 'divide', 'edge_type': 'follows', 'weight': 8, ...},
            ...
        ]
    """
    db_path = get_db_path()
    if not db_path.exists():
        return []

    try:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("""
            SELECT from_token, to_token, edge_type, weight, last_seen
            FROM token_edges
            WHERE from_token = ?
            ORDER BY weight DESC, last_seen DESC
        """, (token_name,))

        edges = [dict(row) for row in cur.fetchall()]
        conn.close()
        return edges

    except Exception:
        return []


def get_incoming_edges_for_token(token_name: str) -> List[dict]:
    """Get all edges where token_name is the target.

    Shows which tokens commonly precede this one.

    Args:
        token_name: Token to look up incoming edges for

    Returns:
        List of dicts sorted by weight (descending)
    """
    db_path = get_db_path()
    if not db_path.exists():
        return []

    try:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("""
            SELECT from_token, to_token, edge_type, weight, last_seen
            FROM token_edges
            WHERE to_token = ?
            ORDER BY weight DESC, last_seen DESC
        """, (token_name,))

        edges = [dict(row) for row in cur.fetchall()]
        conn.close()
        return edges

    except Exception:
        return []


def get_top_edges(limit: int = 20) -> List[dict]:
    """Get the most common token sequences.

    Useful for discovering popular compositions.

    Args:
        limit: Maximum edges to return

    Returns:
        List of dicts sorted by weight (descending)
    """
    db_path = get_db_path()
    if not db_path.exists():
        return []

    try:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("""
            SELECT from_token, to_token, edge_type, weight, last_seen
            FROM token_edges
            ORDER BY weight DESC
            LIMIT ?
        """, (limit,))

        edges = [dict(row) for row in cur.fetchall()]
        conn.close()
        return edges

    except Exception:
        return []
