from unittest.mock import patch

from agent.models.decision import RemediationDecision
from agent.services.llm import SYSTEM_PROMPT

ALERT = {
    "host": "aiops-target",
    "service": "HTTP",
    "state": "CRITICAL",
    "output": "Connection refused",
    "timestamp": "2024-01-01 00:00:00",
}


def test_index_html(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "Agentic AIOps" in r.text


def test_audit_empty(client):
    r = client.get("/api/audit")
    assert r.status_code == 200
    assert r.json()["items"] == []


def test_audit_and_summary_after_alert(client):
    decision = RemediationDecision(action="no_action", reasoning="fine", confidence=0.5)
    with patch("agent.routers.webhook.llm.triage", return_value=decision):
        assert client.post("/alert", json=ALERT).status_code == 200

    items = client.get("/api/audit").json()["items"]
    assert len(items) == 1
    assert items[0]["host"] == "aiops-target"
    assert items[0]["action"] == "no_action"
    assert items[0]["playbook"] == "skipped"

    s = client.get("/api/summary").json()
    assert s["total_alerts"] == 1
    assert s["skipped"] == 1
    assert s["by_action"] == {"no_action": 1}
    assert s["remediation_success"] == 0
    assert s["remediation_failed"] == 0


def test_audit_limit_validation(client):
    assert client.get("/api/audit?limit=0").status_code == 422


def test_system_prompt_not_leaked(client):
    assert SYSTEM_PROMPT not in client.get("/").text
    assert SYSTEM_PROMPT not in client.get("/api/audit").text
    spec = client.get("/openapi.json")
    assert SYSTEM_PROMPT not in spec.text
    assert "/" not in spec.json()["paths"]
