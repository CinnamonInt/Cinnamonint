"""
Per-prompt iteration chain tracking — log each step of sentence reduction.
"""

import sqlite3
from src.config.settings import LOGS_DB, ITERATION_RETENTION_COUNT
from src.cinnamonint_logging.token_edges import record_token_sequence


def _connect():
    """open a connection to the logs database."""
    conn = sqlite3.connect(LOGS_DB)
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    return conn


def log_iteration(prompt_id, iteration_num, sentence_before,
                  token_processed, handler_path, sentence_after,
                  duration_ms):
    """record a single iteration of the reduction loop."""
    with _connect() as conn:
        conn.execute(
            """INSERT INTO iterations
               (prompt_id, iteration_num, sentence_before,
                token_processed, handler_path, sentence_after, duration_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (prompt_id, iteration_num, sentence_before,
             token_processed, handler_path, sentence_after, duration_ms),
        )


def get_iterations(prompt_id):
    """return the full iteration chain for a given prompt."""
    with _connect() as conn:
        rows = conn.execute(
            """SELECT * FROM iterations
               WHERE prompt_id = ?
               ORDER BY iteration_num""",
            (prompt_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def prune_old_iterations():
    """delete iteration data for all but the most recent N prompts.

    keeps the prompt rows intact — only removes the detailed iteration chains.
    """
    with _connect() as conn:
        conn.execute(
            """DELETE FROM iterations
               WHERE prompt_id NOT IN (
                   SELECT id FROM prompts
                   ORDER BY timestamp DESC
                   LIMIT ?
               )""",
            (ITERATION_RETENTION_COUNT,),
        )


def record_prompt_token_sequence(iteration_records):
    """Record which tokens fired in sequence for a prompt.

    Called after all iterations are logged. Builds a token relationship graph
    showing which tokens commonly appear together.

    Args:
        iteration_records: List of tuples (iteration_num, before, keyword, handler_path, after, duration)
                          keyword is the token name that fired in this iteration

    Example:
        User: "5 plus 3 times 2"
        Iterations: plus → times
        Records: plus ──follows→ times (weight 1)

    Over time, this builds a relationship graph showing which sequences are common.
    """
    if not iteration_records:
        return

    # Extract token sequence from iteration records (keyword is index 2)
    token_sequence = [rec[2] for rec in iteration_records]

    # Record the sequence in the token_edges table
    record_token_sequence(token_sequence)
