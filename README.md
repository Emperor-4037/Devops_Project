# Agentic AIOps

An agentic AIOps pipeline: Nagios detects a service failure on a monitored host and POSTs a JSON webhook to a FastAPI agent. The agent triages the alert with a local LLM (llama.cpp via LangChain) into one of a small set of allow-listed remediation actions, a dispatcher runs the matching hardcoded Ansible playbook, and every step — alert, decision, result — is written to a SQLite audit trail.

## Architecture

```mermaid
flowchart LR
    subgraph target["aiops-target"]
        NGINX[nginx]
        NRPE[NRPE daemon]
    end
    subgraph monitoring["aiops-monitoring"]
        NAGIOS[Nagios Core]
        HOOK[notify_webhook.sh]
        AGENT[FastAPI Agent]
        LLM[llama.cpp LLM]
        DB[(SQLite audit.db)]
    end
    NAGIOS -->|checks| NGINX
    NAGIOS -->|check_nrpe| NRPE
    NAGIOS -->|CRITICAL notification| HOOK
    HOOK -->|POST /alert| AGENT
    AGENT --> LLM
    LLM -->|allow-listed action| AGENT
    AGENT -->|ansible-playbook| NGINX
    AGENT --> DB
```

## Prerequisites

- Python >= 3.11 and [uv](https://docs.astral.sh/uv/) (`uv sync` installs all dependencies).
- Terraform (only needed to provision hosts; `infra/terraform` provisions AWS EC2 in ap-south-1, `infra/terraform-libvirt` is the local libvirt alternative).
- Ansible (`ansible-core`) — on Windows run it inside WSL; Ansible does not run natively on Windows.
- A GGUF model for real triage (e.g. a Llama-3.x-Instruct GGUF). Without `MODEL_PATH` the agent still works end-to-end but always decides `no_action`.
- Nagios Core is installed from source on the monitoring host by the `nagios_core` role in `deploy_agent.yml` (under `/usr/local/nagios`, with nagios-plugins and `check_nrpe`).
- **CUDA note (RTX 4060):** the default `llama-cpp-python` wheel is CPU-only. To offload to the GPU rebuild with CUDA:
  `CMAKE_ARGS="-DGGML_CUDA=on" uv pip install --reinstall llama-cpp-python`
  or install a prebuilt cu12x wheel from `https://abetlen.github.io/llama-cpp-python/whl/cu124`.

## Setup

```bash
# 1. Install Python dependencies
uv sync

# 2. Provision two EC2 instances on AWS (ap-south-1) — or use infra/terraform-libvirt for local libvirt VMs
cd infra/terraform
terraform init
terraform apply
export AIOPS_MONITORING_IP=$(terraform output -raw monitoring_ip)
export AIOPS_TARGET_IP=$(terraform output -raw target_ip)
export AIOPS_MONITORING_PRIVATE_IP=$(terraform output -raw monitoring_private_ip)
export AIOPS_TARGET_PRIVATE_IP=$(terraform output -raw target_private_ip)
cd ../..

# On Windows run the playbooks inside WSL (repo at /mnt/d/DEVOPS3_PRO) with:
#   export ANSIBLE_PRIVATE_KEY_FILE=~/.ssh/devops_project_key.pem
#   export ANSIBLE_HOST_KEY_CHECKING=False
#   export AIOPS_MODEL_LOCAL_PATH="/mnt/d/AI Writing Assistant/models/model.gguf"  # optional
# The security group allows only your public IP on 22/80/5666/8000, so the
# hosts talk to each other over their private VPC IPs (self-referencing SG rule).

# 3. Map aiops-monitoring / aiops-target to the private VPC IPs on both hosts
ansible-playbook -i ansible/inventory.ini ansible/playbooks/hosts_entries.yml

# 4. Baseline the target host (nginx + NRPE)
ansible-playbook -i ansible/inventory.ini ansible/playbooks/baseline.yml

# 5. Deploy Nagios Core + the agent to the monitoring host
ansible-playbook -i ansible/inventory.ini ansible/playbooks/deploy_agent.yml
#    Installs Nagios Core 4.5.x + nagios-plugins + check_nrpe under
#    /usr/local/nagios, deploys the agent (uv env + model.gguf), generates the
#    monitoring -> target SSH trust, and starts nagios + aiops-agent under systemd.
```

## Simulating incidents

**Scenario A — nginx down (HTTP CRITICAL):**
```bash
ssh ubuntu@$AIOPS_TARGET_IP 'sudo systemctl stop nginx'
# Nagios flags HTTP CRITICAL -> webhook -> agent -> remediate_nginx playbook
```

**Scenario B — CPU load / memory pressure (CPU Load CRITICAL via NRPE):**
```bash
ssh ubuntu@$AIOPS_TARGET_IP 'stress-ng --cpu 4 --timeout 300 || yes > /dev/null &'
# or fill /tmp:  dd if=/dev/zero of=/tmp/fill bs=1M count=2048
# -> remediate_memory playbook (cleans /tmp, restarts worker service)
```

**Manual test of the webhook:**
```bash
curl -X POST http://localhost:8000/alert \
  -H 'Content-Type: application/json' \
  -d '{"host":"aiops-target","service":"HTTP","state":"CRITICAL","output":"Connection refused","timestamp":"2024-01-01 00:00:00"}'
```

## Audit trail

```bash
sqlite3 data/audit.db
SELECT a.host, a.service, a.state,
       act.action, act.confidence,
       r.playbook, r.returncode
FROM alerts_received a
JOIN agent_actions act ON act.alert_id = a.id
JOIN remediation_results r ON r.action_id = act.id;
```

Or as a Python one-liner:
```bash
python -c "import sqlite3; [print(r) for r in sqlite3.connect('data/audit.db').execute('SELECT a.host, act.action, r.returncode FROM alerts_received a JOIN agent_actions act ON act.alert_id=a.id JOIN remediation_results r ON r.action_id=act.id')]"
```

## Dashboard

Open `http://<agent-host>:8000/` for a read-mostly dashboard (health, summary, audit table, test-alert form). Note: a test alert whose decision is not `no_action` really runs the Ansible playbook.

- `GET /` – dashboard page
- `GET /api/audit?limit=50` – recent alerts with decision and remediation result (newest first)
- `GET /api/summary` – counts by action and remediation outcome
- `GET /health`, `POST /alert` – as above

## Tests

```bash
uv run pytest tests/ -v
uv run pytest --cov=agent --cov-report=term-missing
```

## Security

- The LLM may only pick from an allow-list (`remediate_nginx`, `remediate_memory`, `no_action`); the playbook path comes from a hardcoded map, never from model or user input.
- The alert `host` is validated against a strict hostname regex before being passed as `--extra-vars target_host=...`, blocking extra-vars injection.
- Ansible is invoked with an argv list — no shell — so no shell injection.
- The system prompt is a server-side constant; no endpoint returns it.
- `.env` (model paths, secrets) is gitignored and never committed.
