"""LLM triage service: classifies a Nagios alert into an allow-listed action."""
import logging
from pathlib import Path

from agent.config import PROJECT_ROOT, get_settings
from agent.models.alert import NagiosAlert
from agent.models.decision import RemediationDecision

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an infrastructure triage assistant. You receive a Nagios alert and
must classify it into exactly one of these remediation categories:
"remediate_nginx", "remediate_memory", or "no_action".
Respond ONLY with valid JSON matching the RemediationDecision schema.
Do not include markdown, explanation, or any text outside the JSON object."""

HUMAN_TEMPLATE = """Nagios alert:
- host: {host}
- service: {service}
- state: {state}
- output: {output}
- timestamp: {timestamp}

Classify this alert. Respond with a JSON object with these fields:
- "action": one of "remediate_nginx", "remediate_memory", "no_action"
- "reasoning": short explanation (<= 200 characters)
- "confidence": float between 0.0 and 1.0"""

_chain = None


def _load_chain():
    """Lazy-load and cache the LangChain chain (imports heavy deps only on use)."""
    global _chain
    if _chain is not None:
        return _chain
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_community.chat_models import ChatLlamaCpp

    settings = get_settings()
    llm = ChatLlamaCpp(
        model_path=settings.MODEL_PATH,
        n_gpu_layers=settings.N_GPU_LAYERS,
        n_ctx=settings.N_CTX,
        temperature=settings.LLM_TEMPERATURE,
        max_tokens=settings.LLM_MAX_TOKENS,
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", SYSTEM_PROMPT), ("human", HUMAN_TEMPLATE)]
    )
    _chain = prompt | llm
    return _chain


def _fallback(reason: str) -> RemediationDecision:
    return RemediationDecision(action="no_action", reasoning=reason, confidence=0.0)


def triage(alert: NagiosAlert) -> RemediationDecision:
    settings = get_settings()
    model_path = settings.MODEL_PATH
    if not model_path:
        logger.warning("MODEL_PATH not set; skipping LLM triage")
        return _fallback("MODEL_PATH not configured")
    p = Path(model_path)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    if not p.is_file():
        logger.warning("Model file not found: %s; skipping LLM triage", p)
        return _fallback("model file not found")
    try:
        chain = _load_chain()
        result = chain.invoke(alert.model_dump())
        text = result.content.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return RemediationDecision.model_validate_json(text)
    except Exception as exc:
        logger.error("LLM triage failed: %s", exc)
        return _fallback("triage failed")
