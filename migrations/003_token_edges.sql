-- Migration 003: Token relationship edges
-- Tracks which tokens commonly appear together in sequences
-- Enables discovery: "Which tokens usually follow 'add'?"

CREATE TABLE IF NOT EXISTS token_edges (
    from_token  TEXT NOT NULL REFERENCES tokens(name),
    to_token    TEXT NOT NULL REFERENCES tokens(name),
    edge_type   TEXT NOT NULL DEFAULT 'follows',
    weight      INTEGER NOT NULL DEFAULT 1,
    last_seen   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (from_token, to_token, edge_type)
);

-- Index for fast lookup by source token
CREATE INDEX IF NOT EXISTS idx_token_edges_from ON token_edges(from_token);

-- Index for fast lookup by target token
CREATE INDEX IF NOT EXISTS idx_token_edges_to ON token_edges(to_token);

-- Index for finding high-weight edges (common sequences)
CREATE INDEX IF NOT EXISTS idx_token_edges_weight ON token_edges(weight DESC);
