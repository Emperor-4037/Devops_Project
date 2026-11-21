import json
from types import SimpleNamespace
from unittest.mock import patch

from agent.models.alert import NagiosAlert
from agent.services import llm


def _alert():
    return NagiosAlert(
        host="aiops-target",
        service="HTTP",
        state="CRITICAL",
        output="refused",
        timestamp="t",
    )


def _chain_returning(text):
    class FakeChain:
        def invoke(self, payload):
            return SimpleNamespace(content=text)

    return FakeChain()


def test_no_model_path_falls_back():
    d = llm.triage(_alert())
    assert d.action == "no_action"
    assert d.confidence == 0.0


def test_missing_model_file_falls_back(monkeypatch):
    monkeypatch.setenv("MODEL_PATH", "/nonexistent/model.gguf")
    from agent.config import get_settings

    get_settings.cache_clear()
    try:
        d = llm.triage(_alert())
        assert d.action == "no_action"
        assert d.confidence == 0.0
    finally:
        get_settings.cache_clear()


def _with_model_and_chain(monkeypatch, text, tmp_path):
    model = tmp_path / "m.gguf"
    model.write_bytes(b"fake")
    monkeypatch.setenv("MODEL_PATH", str(model))
    from agent.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setattr(llm, "_chain", None)
    return patch.object(llm, "_load_chain", return_value=_chain_returning(text))


def test_valid_json_parsed(monkeypatch, tmp_path):
    payload = json.dumps(
        {"action": "remediate_nginx", "reasoning": "http down", "confidence": 0.9}
    )
    with _with_model_and_chain(monkeypatch, payload, tmp_path):
        d = llm.triage(_alert())
    assert d.action == "remediate_nginx"
    assert d.confidence == 0.9


def test_garbage_falls_back(monkeypatch, tmp_path):
    with _with_model_and_chain(monkeypatch, "not json at all", tmp_path):
        d = llm.triage(_alert())
    assert d.action == "no_action"
    assert d.confidence == 0.0


def test_out_of_allowlist_falls_back(monkeypatch, tmp_path):
    payload = json.dumps(
        {"action": "rm_everything", "reasoning": "x", "confidence": 0.5}
    )
    with _with_model_and_chain(monkeypatch, payload, tmp_path):
        d = llm.triage(_alert())
    assert d.action == "no_action"
    assert d.confidence == 0.0


def test_reasoning_too_long_falls_back(monkeypatch, tmp_path):
    payload = json.dumps(
        {"action": "no_action", "reasoning": "x" * 300, "confidence": 0.5}
    )
    with _with_model_and_chain(monkeypatch, payload, tmp_path):
        d = llm.triage(_alert())
    assert d.action == "no_action"
    assert d.confidence == 0.0


def test_markdown_fences_stripped(monkeypatch, tmp_path):
    payload = "```json\n" + json.dumps(
        {"action": "remediate_memory", "reasoning": "load high", "confidence": 0.7}
    ) + "\n```"
    with _with_model_and_chain(monkeypatch, payload, tmp_path):
        d = llm.triage(_alert())
    assert d.action == "remediate_memory"
