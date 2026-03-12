import aiohttp
import uuid
from backend.config import settings

async def escalate_to_webhook(message: str, category: str, urgency: str) -> str:
    """
    Sends an escalation notification to a configured webhook (e.g., Slack).
    Returns a unique ticket reference.
    """
    ticket_ref = f"ESC-{uuid.uuid4().hex[:8].upper()}"
    
    payload = {
        "text": f"🚨 *Escalation Required*\n*Ref:* {ticket_ref}\n*Category:* {category}\n*Urgency:* {urgency}\n*Message:* {message}"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(settings.ESCALATION_WEBHOOK_URL, json=payload) as response:
                if response.status != 200:
                    print(f"Failed to send escalation: {response.status}")
    except Exception as e:
        print(f"Error sending escalation: {e}")
        
    return ticket_ref
