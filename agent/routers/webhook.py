"""POST /alert: receive a Nagios alert, triage it, dispatch remediation, audit."""
import logging

from fastapi import APIRouter

from agent.config import get_settings
from agent.models.alert import NagiosAlert
from agent.services import audit, dispatcher, llm

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/alert")
def receive_alert(alert: NagiosAlert) -> dict:
    settings = get_settings()
    db_path = settings.DB_PATH

    alert_id = audit.record_alert(db_path, alert)
    decision = llm.triage(alert)
    action_id = audit.record_action(db_path, alert_id, decision)

    returncode = None
    if decision.action != "no_action":
        try:
            result = dispatcher.run(decision.action, alert.host)
        except ValueError as exc:
            logger.error("dispatch rejected: %s", exc)
            audit.record_result(
                db_path, action_id, "rejected", None, "", str(exc)
            )
        else:
            audit.record_result(
                db_path,
                action_id,
                result.playbook,
                result.returncode,
                result.stdout,
                result.stderr,
            )
            returncode = result.returncode
    else:
        audit.record_result(db_path, action_id, "skipped", None, "", "")

    return {
        "alert_id": alert_id,
        "action": decision.action,
        "confidence": decision.confidence,
        "returncode": returncode,
    }
