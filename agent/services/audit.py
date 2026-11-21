"""SQLite audit trail for alerts, decisions and remediation results."""
import sqlite3
from pathlib import Path

from agent.models.alert import NagiosAlert
from agent.models.decision import RemediationDecision

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def _connect(db_path: str) -> sqlite3.Connection:
    path = Path(db_path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str) -> None:
    conn = _connect(db_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text())
        conn.commit()
    finally:
        conn.close()


def record_alert(db_path: str, alert: NagiosAlert) -> int:
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO alerts_received (host, service, state, output) VALUES (?, ?, ?, ?)",
            (alert.host, alert.service, alert.state, alert.output),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def record_action(db_path: str, alert_id: int, decision: RemediationDecision) -> int:
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO agent_actions (alert_id, action, reasoning, confidence) VALUES (?, ?, ?, ?)",
            (alert_id, decision.action, decision.reasoning, decision.confidence),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def record_result(
    db_path: str,
    action_id: int,
    playbook: str,
    returncode,
    stdout: str,
    stderr: str,
) -> int:
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO remediation_results (action_id, playbook, returncode, stdout, stderr) "
            "VALUES (?, ?, ?, ?, ?)",
            (action_id, playbook, returncode, stdout, stderr),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()
