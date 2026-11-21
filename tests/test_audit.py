import sqlite3

import pytest

from agent.models.alert import NagiosAlert
from agent.models.decision import RemediationDecision
from agent.services import audit


def _alert():
    return NagiosAlert(
        host="aiops-target",
        service="HTTP",
        state="CRITICAL",
        output="refused",
        timestamp="t",
    )


def test_full_chain_and_fk(tmp_db):
    db = str(tmp_db)
    audit.init_db(db)
    alert_id = audit.record_alert(db, _alert())
    decision = RemediationDecision(
        action="remediate_nginx", reasoning="http down", confidence=0.9
    )
    action_id = audit.record_action(db, alert_id, decision)
    result_id = audit.record_result(db, action_id, "pb.yml", 0, "out", "err")

    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    alert = conn.execute("SELECT * FROM alerts_received WHERE id=?", (alert_id,)).fetchone()
    action = conn.execute("SELECT * FROM agent_actions WHERE id=?", (action_id,)).fetchone()
    result = conn.execute(
        "SELECT * FROM remediation_results WHERE id=?", (result_id,)
    ).fetchone()
    assert alert["host"] == "aiops-target"
    assert action["alert_id"] == alert["id"]
    assert result["action_id"] == action["id"]
    assert result["returncode"] == 0
    conn.close()


def test_foreign_key_enforced(tmp_db):
    db = str(tmp_db)
    audit.init_db(db)
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA foreign_keys = ON")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO agent_actions (alert_id, action, reasoning, confidence) "
            "VALUES (999, 'no_action', 'x', 0.0)"
        )
    conn.close()


def test_skipped_result(tmp_db):
    db = str(tmp_db)
    audit.init_db(db)
    alert_id = audit.record_alert(db, _alert())
    action_id = audit.record_action(
        db, alert_id, RemediationDecision(action="no_action", reasoning="ok", confidence=0.0)
    )
    rid = audit.record_result(db, action_id, "skipped", None, "", "")
    conn = sqlite3.connect(db)
    row = conn.execute(
        "SELECT playbook, returncode FROM remediation_results WHERE id=?", (rid,)
    ).fetchone()
    assert row == ("skipped", None)
    conn.close()
