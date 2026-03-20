import aiohttp
import uuid
import json
from datetime import datetime
from backend.config import settings

async def escalate_to_webhook(
    message: str,
    category: str,
    urgency: str,
    session_id: str = None,
    retrieved_context: str = None,
    confidence: float = None,
    query: str = None
) -> str:
    """
    Sends an escalation notification to a configured webhook (e.g., Slack).
    Returns a unique ticket reference.

    Enhanced payload per PRD includes:
    - query: The original user query
    - session_id: User session identifier
    - retrieved_context: Context chunks retrieved from RAG
    - confidence: Confidence score of the response
    - timestamp: When escalation occurred
    """
    ticket_ref = f"ESC-{uuid.uuid4().hex[:8].upper()}"
    timestamp = datetime.utcnow().isoformat()

    # Build enhanced payload
    payload_data = {
        "ticket_ref": ticket_ref,
        "category": category,
        "urgency": urgency,
        "timestamp": timestamp,
        "query": query or message,
        "session_id": session_id,
        "confidence": confidence,
        "retrieved_context": retrieved_context[:500] if retrieved_context else None  # Truncate for webhook
    }

    # Format for Slack webhook
    slack_message = {
        "text": f"🚨 *Escalation Required*\n*Ref:* {ticket_ref}\n*Category:* {category}\n*Urgency:* {urgency}",
        "attachments": [{
            "color": "danger" if urgency == "high" else "warning",
            "fields": [
                {"title": "Query", "value": (query or message)[:200], "short": False},
                {"title": "Session ID", "value": str(session_id) if session_id else "N/A", "short": True},
                {"title": "Confidence", "value": f"{confidence:.2%}" if confidence else "N/A", "short": True},
                {"title": "Timestamp", "value": timestamp, "short": True}
            ]
        }]
    }

    # Log escalation for analytics
    print(f"[ESCALATION] {ticket_ref} | {category} | {urgency} | {timestamp}")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(settings.ESCALATION_WEBHOOK_URL, json=slack_message) as response:
                if response.status != 200:
                    print(f"Failed to send escalation: {response.status}")
    except Exception as e:
        print(f"Error sending escalation: {e}")

    return ticket_ref


async def log_ai_interest_to_crm(session_id: str, query: str, interest_type: str = "AI_SERVICES"):
    """
    Logs AI service interest signals to CRM/analytics pipeline.
    This is a placeholder for actual CRM integration (e.g., Salesforce, HubSpot).
    """
    log_entry = {
        "session_id": session_id,
        "query": query,
        "interest_type": interest_type,
        "timestamp": datetime.utcnow().isoformat()
    }

    # In production, send to CRM webhook or API
    # For now, log to console for tracking
    print(f"[CRM LOG] AI Interest: {json.dumps(log_entry)}")

    # Placeholder: Could store in database or send to analytics
    return log_entry
