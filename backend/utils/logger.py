"""
Structured Logging Utility for Enterprise Chatbot

Provides structured logging for all LLM calls with:
- latency, token count, domain, intent, resolution status
Per PRD observability requirements.
"""

import logging
import time
import json
from datetime import datetime
from typing import Optional, Dict, Any
from contextvars import ContextVar

# Context variable for request tracking
request_context: ContextVar[Dict[str, Any]] = ContextVar('request_context', default={})


def init_logging(level=logging.INFO):
    """Initialize structured logging for the application."""
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('chatbot.log')
        ]
    )


def set_request_context(session_id: str, domain: str, **kwargs):
    """Set context for the current request."""
    request_context.set({
        "session_id": session_id,
        "domain": domain,
        **kwargs
    })


def log_llm_call(
    model: str,
    messages: list,
    latency_ms: float,
    tokens_used: int,
    domain: str,
    intent: str,
    resolution_status: str = "unknown",
    confidence: Optional[float] = None,
    extra: Optional[Dict] = None
):
    """
    Log an LLM API call with structured data.

    Args:
        model: The model used (e.g., "gpt-4o", "gpt-4o-mini")
        messages: The messages sent to the LLM (sanitized)
        latency_ms: Request latency in milliseconds
        tokens_used: Total tokens consumed
        domain: Domain (SERVICES, CAREER, etc.)
        intent: Intent classification
        resolution_status: Status (resolved, escalated, error)
        confidence: Confidence score if applicable
        extra: Additional fields to log
    """
    log_entry = {
        "event": "llm_call",
        "timestamp": datetime.utcnow().isoformat(),
        "model": model,
        "latency_ms": latency_ms,
        "tokens": tokens_used,
        "domain": domain,
        "intent": intent,
        "resolution_status": resolution_status,
        "confidence": confidence,
        "session_id": request_context.get({}).get("session_id"),
        **(extra or {})
    }

    # Log as JSON for easy parsing
    logging.info(json.dumps(log_entry))


def log_agent_action(
    agent: str,
    action: str,
    status: str,
    duration_ms: float,
    extra: Optional[Dict] = None
):
    """Log an agent action (e.g., RAG retrieval, state transition)."""
    log_entry = {
        "event": "agent_action",
        "timestamp": datetime.utcnow().isoformat(),
        "agent": agent,
        "action": action,
        "status": status,
        "duration_ms": duration_ms,
        "session_id": request_context.get({}).get("session_id"),
        **(extra or {})
    }

    logging.info(json.dumps(log_entry))


def log_escalation(
    category: str,
    urgency: str,
    ticket_ref: str,
    reason: str,
    confidence: Optional[float] = None
):
    """Log an escalation event."""
    log_entry = {
        "event": "escalation",
        "timestamp": datetime.utcnow().isoformat(),
        "category": category,
        "urgency": urgency,
        "ticket_ref": ticket_ref,
        "reason": reason,
        "confidence": confidence,
        "session_id": request_context.get({}).get("session_id")
    }

    logging.warning(json.dumps(log_entry))


class LLMLogger:
    """
    Context manager for timing LLM calls and automatically logging them.
    """

    def __init__(self, model: str, domain: str, intent: str, messages: list):
        self.model = model
        self.domain = domain
        self.intent = intent
        self.messages = messages
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            latency_ms = (time.time() - self.start_time) * 1000

            status = "error" if exc_type else "success"
            tokens = getattr(exc_val, 'tokens', None) or 0  # Optional token tracking

            log_llm_call(
                model=self.model,
                messages=self.messages,
                latency_ms=latency_ms,
                tokens_used=tokens,
                domain=self.domain,
                intent=self.intent,
                resolution_status=status
            )


def get_session_stats(session_id: str) -> Dict[str, Any]:
    """
    Get statistics for a session (placeholder - would query logs in production).
    """
    return {
        "session_id": session_id,
        "total_calls": 0,
        "total_tokens": 0,
        "total_latency_ms": 0,
        "escalations": 0
    }


if __name__ == "__main__":
    init_logging()
    log_llm_call(
        model="gpt-4o",
        messages=[{"role": "user", "content": "test"}],
        latency_ms=1234.5,
        tokens_used=150,
        domain="SERVICES",
        intent="SERVICES_AI",
        resolution_status="resolved",
        confidence=0.85
    )
