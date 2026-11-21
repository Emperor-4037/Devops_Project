import sqlite3
from unittest.mock import patch

from agent.models.decision import RemediationDecision
from agent.services import dispatcher
from agent.services.llm import SYSTEM_PROMPT

ALERT = {
    "host": "aiops-target",
    "service": "HTTP",
    "state": "CRITICAL",
    "output": "Connection refused",
    "timestamp": "2024-01-01 00:00:00",
}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_alert_bad_body_422(client):
    r = client.post("/alert", json={"host": "x"})
    assert r.status_code == 422


def test_alert_remediate_flow(client, tmp_db):
    decision = RemediationDecision(
        action="remediate_nginx", reasoning="http down", confidence=0.9
    )
    fake = dispatcher.DispatchResult(
        playbook="ansible/playbooks/remediate_nginx.yml",
        stdout="done",
        stderr="",
        returncode=0,
    )
    with patch("agent.routers.webhook.llm.triage", return_value=decision), patch(
        "agent.routers.webhook.dispatcher.run", return_value=fake
    ) as run_mock:
        r = client.post("/alert", json=ALERT)
    assert r.status_code == 200
    body = r.json()
    assert body["action"] == "remediate_nginx"
    assert body["returncode"] == 0
    run_mock.assert_called_once_with("remediate_nginx", "aiops-target")

    conn = sqlite3.connect(str(tmp_db))
    rows = conn.execute(
        "SELECT a.host, act.action, res.returncode FROM alerts_received a "
        "JOIN agent_actions act ON act.alert_id = a.id "
        "JOIN remediation_results res ON res.action_id = act.id"
    ).fetchall()
    assert rows == [("aiops-target", "remediate_nginx", 0)]
    conn.close()


def test_alert_no_action_skipped(client, tmp_db):
    decision = RemediationDecision(
        action="no_action", reasoning="fine", confidence=0.5
    )
    with patch("agent.routers.webhook.llm.triage", return_value=decision), patch(
        "agent.routers.webhook.dispatcher.run"
    ) as run_mock:
        r = client.post("/alert", json=ALERT)
    assert r.status_code == 200
    assert r.json()["returncode"] is None
    run_mock.assert_not_called()

    conn = sqlite3.connect(str(tmp_db))
    row = conn.execute(
        "SELECT playbook, returncode FROM remediation_results"
    ).fetchone()
    assert row == ("skipped", None)
    conn.close()


def test_system_prompt_not_leaked(client):
    r = client.get("/openapi.json")
    assert SYSTEM_PROMPT not in r.text
    r = client.get("/health")
    assert SYSTEM_PROMPT not in r.text
