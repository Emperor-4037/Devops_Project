CREATE TABLE IF NOT EXISTS alerts_received (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    host TEXT,
    service TEXT,
    state TEXT,
    output TEXT,
    received_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS agent_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id INTEGER REFERENCES alerts_received(id),
    action TEXT,
    reasoning TEXT,
    confidence REAL,
    decided_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS remediation_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action_id INTEGER REFERENCES agent_actions(id),
    playbook TEXT,
    returncode INTEGER,
    stdout TEXT,
    stderr TEXT,
    completed_at TEXT DEFAULT (datetime('now'))
);
