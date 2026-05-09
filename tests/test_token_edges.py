#!/usr/bin/env python3
"""
tests/test_token_edges.py — Tests for token relationship edges.

Tests:
  - Recording token sequences (edge creation, weight increment)
  - Querying edges (outgoing, incoming, top)
  - REPL command (list-edges with variants)
  - Weight accumulation over multiple sequences
"""

import unittest
import sqlite3
import tempfile
import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.cinnamonint_logging.token_edges import (
    record_token_sequence,
    get_edges_for_token,
    get_incoming_edges_for_token,
    get_top_edges,
    get_db_path,
)
from src.commands.list_edges import list_edges


class TestTokenEdgeRecording(unittest.TestCase):
    """Test recording token sequences as edges."""

    def setUp(self):
        """Create a temporary test database."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_db = os.path.join(self.temp_dir, "test_registry.db")

        # Create schema
        conn = sqlite3.connect(self.test_db)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tokens (
                name TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                source TEXT NOT NULL,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS token_edges (
                from_token  TEXT NOT NULL REFERENCES tokens(name),
                to_token    TEXT NOT NULL REFERENCES tokens(name),
                edge_type   TEXT NOT NULL DEFAULT 'follows',
                weight      INTEGER NOT NULL DEFAULT 1,
                last_seen   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (from_token, to_token, edge_type)
            )
        """)

        # Register test tokens
        tokens = [
            ("add", "math", "builtin"),
            ("multiply", "math", "builtin"),
            ("divide", "math", "builtin"),
            ("subtract", "math", "builtin"),
            ("format", "string", "builtin"),
        ]
        for name, category, source in tokens:
            conn.execute(
                "INSERT INTO tokens (name, category, source) VALUES (?, ?, ?)",
                (name, category, source),
            )

        conn.commit()
        conn.close()

    def tearDown(self):
        """Clean up temporary database."""
        import shutil
        shutil.rmtree(self.temp_dir)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_record_single_sequence(self, mock_db_path):
        """Record a simple token sequence."""
        mock_db_path.return_value = Path(self.test_db)

        sequence = ["add", "multiply"]
        count = record_token_sequence(sequence)

        self.assertEqual(count, 1)

        # Verify edge was created
        conn = sqlite3.connect(self.test_db)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM token_edges WHERE from_token = ? AND to_token = ?",
            ("add", "multiply"),
        )
        edge = cur.fetchone()
        conn.close()

        self.assertIsNotNone(edge)
        self.assertEqual(edge["weight"], 1)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_weight_increment(self, mock_db_path):
        """Weight increments on repeated sequences."""
        mock_db_path.return_value = Path(self.test_db)

        sequence = ["add", "multiply"]

        # Record twice
        record_token_sequence(sequence)
        record_token_sequence(sequence)

        # Verify weight is 2
        conn = sqlite3.connect(self.test_db)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            "SELECT weight FROM token_edges WHERE from_token = ? AND to_token = ?",
            ("add", "multiply"),
        )
        row = cur.fetchone()
        conn.close()

        self.assertEqual(row["weight"], 2)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_multiple_pairs(self, mock_db_path):
        """Record multiple token pairs from a single sequence."""
        mock_db_path.return_value = Path(self.test_db)

        # Sequence: add → multiply → divide
        sequence = ["add", "multiply", "divide"]
        count = record_token_sequence(sequence)

        # Should record 2 edges (consecutive pairs)
        self.assertEqual(count, 2)

        conn = sqlite3.connect(self.test_db)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Check both edges exist
        cur.execute(
            "SELECT COUNT(*) as cnt FROM token_edges WHERE from_token IN (?, ?)",
            ("add", "multiply"),
        )
        cnt = cur.fetchone()["cnt"]
        conn.close()

        self.assertEqual(cnt, 2)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_empty_sequence(self, mock_db_path):
        """Empty sequence records nothing."""
        mock_db_path.return_value = Path(self.test_db)

        count = record_token_sequence([])
        self.assertEqual(count, 0)

        count = record_token_sequence(["single"])
        self.assertEqual(count, 0)


class TestTokenEdgeQueries(unittest.TestCase):
    """Test querying token edges."""

    def setUp(self):
        """Create and populate test database."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_db = os.path.join(self.temp_dir, "test_registry.db")

        conn = sqlite3.connect(self.test_db)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tokens (
                name TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                source TEXT NOT NULL,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS token_edges (
                from_token  TEXT NOT NULL REFERENCES tokens(name),
                to_token    TEXT NOT NULL REFERENCES tokens(name),
                edge_type   TEXT NOT NULL DEFAULT 'follows',
                weight      INTEGER NOT NULL DEFAULT 1,
                last_seen   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (from_token, to_token, edge_type)
            )
        """)

        # Register tokens
        tokens = [
            ("add", "math", "builtin"),
            ("multiply", "math", "builtin"),
            ("divide", "math", "builtin"),
            ("subtract", "math", "builtin"),
        ]
        for name, category, source in tokens:
            conn.execute(
                "INSERT INTO tokens (name, category, source) VALUES (?, ?, ?)",
                (name, category, source),
            )

        # Add sample edges
        edges = [
            ("add", "multiply", "follows", 15),
            ("add", "divide", "follows", 8),
            ("add", "subtract", "follows", 3),
            ("multiply", "divide", "follows", 12),
            ("multiply", "add", "follows", 5),
        ]
        for from_t, to_t, etype, weight in edges:
            conn.execute(
                """INSERT INTO token_edges (from_token, to_token, edge_type, weight)
                   VALUES (?, ?, ?, ?)""",
                (from_t, to_t, etype, weight),
            )

        conn.commit()
        conn.close()

    def tearDown(self):
        """Clean up."""
        import shutil
        shutil.rmtree(self.temp_dir)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_get_outgoing_edges(self, mock_db_path):
        """Query tokens that follow a given token."""
        mock_db_path.return_value = Path(self.test_db)

        edges = get_edges_for_token("add")

        self.assertEqual(len(edges), 3)
        # Should be sorted by weight descending
        self.assertEqual(edges[0]["to_token"], "multiply")
        self.assertEqual(edges[0]["weight"], 15)
        self.assertEqual(edges[1]["to_token"], "divide")
        self.assertEqual(edges[1]["weight"], 8)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_get_incoming_edges(self, mock_db_path):
        """Query tokens that precede a given token."""
        mock_db_path.return_value = Path(self.test_db)

        edges = get_incoming_edges_for_token("multiply")

        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0]["from_token"], "add")
        self.assertEqual(edges[0]["weight"], 15)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_get_top_edges(self, mock_db_path):
        """Query most common token sequences."""
        mock_db_path.return_value = Path(self.test_db)

        edges = get_top_edges(limit=3)

        self.assertEqual(len(edges), 3)
        # Should be sorted by weight descending
        self.assertEqual(edges[0]["from_token"], "add")
        self.assertEqual(edges[0]["to_token"], "multiply")
        self.assertEqual(edges[0]["weight"], 15)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_no_edges_for_token(self, mock_db_path):
        """Token with no edges returns empty list."""
        mock_db_path.return_value = Path(self.test_db)

        edges = get_edges_for_token("subtract")
        self.assertEqual(len(edges), 0)


class TestListEdgesCommand(unittest.TestCase):
    """Test the list-edges REPL command."""

    def setUp(self):
        """Create test database with sample data."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_db = os.path.join(self.temp_dir, "test_registry.db")

        conn = sqlite3.connect(self.test_db)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tokens (
                name TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                source TEXT NOT NULL,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS token_edges (
                from_token  TEXT NOT NULL REFERENCES tokens(name),
                to_token    TEXT NOT NULL REFERENCES tokens(name),
                edge_type   TEXT NOT NULL DEFAULT 'follows',
                weight      INTEGER NOT NULL DEFAULT 1,
                last_seen   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (from_token, to_token, edge_type)
            )
        """)

        tokens = [
            ("add", "math", "builtin"),
            ("multiply", "math", "builtin"),
            ("divide", "math", "builtin"),
        ]
        for name, category, source in tokens:
            conn.execute(
                "INSERT INTO tokens (name, category, source) VALUES (?, ?, ?)",
                (name, category, source),
            )

        edges = [
            ("add", "multiply", "follows", 15),
            ("add", "divide", "follows", 8),
            ("multiply", "divide", "follows", 12),
        ]
        for from_t, to_t, etype, weight in edges:
            conn.execute(
                """INSERT INTO token_edges (from_token, to_token, edge_type, weight)
                   VALUES (?, ?, ?, ?)""",
                (from_t, to_t, etype, weight),
            )

        conn.commit()
        conn.close()

    def tearDown(self):
        """Clean up."""
        import shutil
        shutil.rmtree(self.temp_dir)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_list_edges_outgoing(self, mock_db_path):
        """list-edges <token> shows outgoing edges."""
        mock_db_path.return_value = Path(self.test_db)

        # Should not raise
        list_edges(["add"])

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_list_edges_incoming(self, mock_db_path):
        """list-edges incoming <token> shows incoming edges."""
        mock_db_path.return_value = Path(self.test_db)

        # Should not raise
        list_edges(["incoming", "multiply"])

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_list_edges_top(self, mock_db_path):
        """list-edges top shows most common sequences."""
        mock_db_path.return_value = Path(self.test_db)

        # Should not raise
        list_edges(["top"])

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_list_edges_no_args(self, mock_db_path):
        """list-edges with no args shows usage."""
        mock_db_path.return_value = Path(self.test_db)

        # Should not raise, just show usage
        list_edges([])


class TestTokenEdgeIntegration(unittest.TestCase):
    """Integration tests: record sequences and query them."""

    def setUp(self):
        """Create test database."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_db = os.path.join(self.temp_dir, "test_registry.db")

        conn = sqlite3.connect(self.test_db)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tokens (
                name TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                source TEXT NOT NULL,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS token_edges (
                from_token  TEXT NOT NULL REFERENCES tokens(name),
                to_token    TEXT NOT NULL REFERENCES tokens(name),
                edge_type   TEXT NOT NULL DEFAULT 'follows',
                weight      INTEGER NOT NULL DEFAULT 1,
                last_seen   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (from_token, to_token, edge_type)
            )
        """)

        tokens = ["add", "multiply", "divide", "subtract", "round", "format"]
        for name in tokens:
            conn.execute(
                "INSERT INTO tokens (name, category, source) VALUES (?, ?, ?)",
                (name, "misc", "builtin"),
            )

        conn.commit()
        conn.close()

    def tearDown(self):
        """Clean up."""
        import shutil
        shutil.rmtree(self.temp_dir)

    @patch("src.cinnamonint_logging.token_edges.get_db_path")
    def test_workflow(self, mock_db_path):
        """Record sequences, then query them."""
        mock_db_path.return_value = Path(self.test_db)

        # Record some sequences
        record_token_sequence(["add", "multiply", "divide"])
        record_token_sequence(["add", "multiply"])
        record_token_sequence(["multiply", "divide"])
        record_token_sequence(["add", "subtract", "round"])

        # Query: what follows add?
        edges = get_edges_for_token("add")
        self.assertEqual(len(edges), 2)  # multiply and subtract
        self.assertEqual(edges[0]["to_token"], "multiply")  # weight 2
        self.assertEqual(edges[0]["weight"], 2)

        # Query: what precedes divide?
        edges = get_incoming_edges_for_token("divide")
        self.assertEqual(len(edges), 1)  # only multiply
        self.assertEqual(edges[0]["from_token"], "multiply")
        self.assertEqual(edges[0]["weight"], 2)

        # Query: top sequences
        edges = get_top_edges(limit=5)
        self.assertGreater(len(edges), 0)


if __name__ == "__main__":
    unittest.main()
