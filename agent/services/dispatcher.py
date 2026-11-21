"""Dispatcher: maps allow-listed actions to hardcoded Ansible playbooks."""
import logging
import re
import subprocess
from dataclasses import dataclass

from agent.config import PROJECT_ROOT, get_settings

logger = logging.getLogger(__name__)

PLAYBOOK_MAP = {
    "remediate_nginx": "ansible/playbooks/remediate_nginx.yml",
    "remediate_memory": "ansible/playbooks/remediate_memory.yml",
}

HOST_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,252}$")

# Ansible inventory group names / reserved patterns that must never be used
# as a target_host (they could fan a remediation out to every host).
RESERVED_NAMES = {"all", "ungrouped", "localhost", "monitoring", "target"}


@dataclass
class DispatchResult:
    playbook: str
    stdout: str
    stderr: str
    returncode: int


def run(action: str, host: str) -> DispatchResult | None:
    if action == "no_action":
        return None
    if action not in PLAYBOOK_MAP:
        raise ValueError(f"unknown action: {action}")
    if host.lower() in RESERVED_NAMES:
        raise ValueError(f"reserved host name: {host!r}")
    if not HOST_PATTERN.match(host):
        raise ValueError(f"invalid host: {host!r}")

    settings = get_settings()
    playbook = PLAYBOOK_MAP[action]
    inventory = str(PROJECT_ROOT / settings.ANSIBLE_INVENTORY)
    argv = [
        "ansible-playbook",
        "-i",
        inventory,
        playbook,
        "--extra-vars",
        f"target_host={host}",
    ]
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=settings.ANSIBLE_TIMEOUT,
            cwd=PROJECT_ROOT,
        )
        return DispatchResult(
            playbook=playbook,
            stdout=proc.stdout,
            stderr=proc.stderr,
            returncode=proc.returncode,
        )
    except FileNotFoundError:
        logger.error("ansible-playbook not installed")
        return DispatchResult(
            playbook=playbook,
            stdout="",
            stderr="ansible-playbook executable not found",
            returncode=127,
        )
    except subprocess.TimeoutExpired as exc:
        logger.error("ansible-playbook timed out after %ss", settings.ANSIBLE_TIMEOUT)
        return DispatchResult(
            playbook=playbook,
            stdout=exc.stdout or "" if isinstance(exc.stdout, str) else "",
            stderr=f"timed out after {settings.ANSIBLE_TIMEOUT}s",
            returncode=124,
        )
