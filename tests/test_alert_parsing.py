import pytest
from pydantic import ValidationError

from agent.models.alert import NagiosAlert

VALID = {
    "host": "aiops-target",
    "service": "HTTP",
    "state": "CRITICAL",
    "output": "Connection refused",
    "timestamp": "2024-01-01 00:00:00",
}


@pytest.mark.parametrize(
    "overrides,ok",
    [
        ({"state": "CRITICAL"}, True),
        ({"state": "OK"}, True),
        ({"state": "WARNING"}, True),
        ({"state": "BOGUS"}, False),
        ({"output": ""}, True),
        ({"extra_field": "ignored"}, True),
    ],
)
def test_alert_parsing(overrides, ok):
    payload = {**VALID, **overrides}
    if ok:
        alert = NagiosAlert(**payload)
        assert alert.host == "aiops-target"
        assert not hasattr(alert, "extra_field")
    else:
        with pytest.raises(ValidationError):
            NagiosAlert(**payload)


def test_missing_field_fails():
    bad = {k: v for k, v in VALID.items() if k != "host"}
    with pytest.raises(ValidationError):
        NagiosAlert(**bad)
