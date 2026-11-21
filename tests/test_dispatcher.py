from unittest.mock import patch

import pytest

from agent.services import dispatcher


def test_playbook_map_paths():
    assert dispatcher.PLAYBOOK_MAP["remediate_nginx"] == "ansible/playbooks/remediate_nginx.yml"
    assert dispatcher.PLAYBOOK_MAP["remediate_memory"] == "ansible/playbooks/remediate_memory.yml"


def test_no_action_returns_none_and_no_subprocess():
    with patch("agent.services.dispatcher.subprocess.run") as m:
        assert dispatcher.run("no_action", "aiops-target") is None
        m.assert_not_called()


def test_unknown_action_raises():
    with patch("agent.services.dispatcher.subprocess.run") as m:
        with pytest.raises(ValueError):
            dispatcher.run("rm_rf", "aiops-target")
        m.assert_not_called()


def test_valid_action_argv():
    with patch("agent.services.dispatcher.subprocess.run") as m:
        m.return_value.returncode = 0
        m.return_value.stdout = "ok"
        m.return_value.stderr = ""
        res = dispatcher.run("remediate_nginx", "aiops-target")
        argv = m.call_args[0][0]
        assert argv[0] == "ansible-playbook"
        assert argv[1] == "-i"
        assert "ansible/playbooks/remediate_nginx.yml" in argv
        assert "target_host=aiops-target" in argv
        assert res.returncode == 0
        assert res.playbook == "ansible/playbooks/remediate_nginx.yml"


@pytest.mark.parametrize("host", ["all", "ALL", "ungrouped", "localhost", "monitoring", "target"])
def test_reserved_names_rejected(host):
    with patch("agent.services.dispatcher.subprocess.run") as m:
        with pytest.raises(ValueError):
            dispatcher.run("remediate_nginx", host)
        m.assert_not_called()


@pytest.mark.parametrize("host", ["x foo=bar", "-e", "host;rm -rf /", "a b"])
def test_malicious_host_rejected(host):
    with patch("agent.services.dispatcher.subprocess.run") as m:
        with pytest.raises(ValueError):
            dispatcher.run("remediate_nginx", host)
        m.assert_not_called()


def test_file_not_found_returns_127():
    with patch(
        "agent.services.dispatcher.subprocess.run", side_effect=FileNotFoundError
    ):
        res = dispatcher.run("remediate_nginx", "aiops-target")
        assert res.returncode == 127
        assert "not found" in res.stderr
