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


def list_recent(db_path: str, limit: int = 50) -> list[dict]:
    conn = _connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT a.id AS alert_id, a.host, a.service, a.state, a.output, a.received_at, "
            "act.action, act.reasoning, act.confidence, act.decided_at, "
            "r.playbook, r.returncode, r.stdout, r.stderr, r.completed_at "
            "FROM alerts_received a "
            "LEFT JOIN agent_actions act ON act.alert_id = a.id "
            "LEFT JOIN remediation_results r ON r.action_id = act.id "
            "ORDER BY a.id DESC, act.id DESC, r.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        items = [dict(row) for row in rows]
    finally:
        conn.close()
    for item in items:
        for key in ("stdout", "stderr"):
            if item[key]:
                item[key] = item[key][-2000:]
    return items


def summary(db_path: str) -> dict:
    conn = _connect(db_path)
    try:
        total = conn.execute("SELECT COUNT(*) FROM alerts_received").fetchone()[0]
        by_action = {
            action: count
            for action, count in conn.execute(
                "SELECT action, COUNT(*) FROM agent_actions "
                "WHERE action IS NOT NULL GROUP BY action"
            )
        }
        success, failed, skipped = conn.execute(
            "SELECT "
            "COALESCE(SUM(returncode = 0), 0), "
            "COALESCE(SUM(returncode IS NOT NULL AND returncode != 0), 0), "
            "COALESCE(SUM(playbook IN ('skipped', 'rejected')), 0) "
            "FROM remediation_results"
        ).fetchone()
    finally:
        conn.close()
    return {
        "total_alerts": total,
        "by_action": by_action,
        "remediation_success": success,
        "remediation_failed": failed,
        "skipped": skipped,
    }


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
