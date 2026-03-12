import json
from openai import OpenAI
from backend.config import settings
from backend.rag.retriever import retrieve_context
from backend.utils.ticket_manager import create_ticket

CUSTOMER_SYSTEM_PROMPT = """
You are a Rannlab Technologies Support Specialist. 
Your goal is to resolve customer issues using troubleshooting runbooks and known issues.
1. Extract entities: product, error code, issue type, severity.
2. Search RAG for resolutions.
3. If resolution found (confidence >= 0.8), provide it and ask for confirmation.
4. If unresolved or no solution found, create a support ticket.
"""

client = OpenAI(api_key=settings.OPENAI_API_KEY)

async def handle_customer_query(message: str, session_id: str) -> dict:
    """
    Handles customer support queries.
    """
    # 1. Entity Extraction
    extract_prompt = f"Extract product, error_code, issue_type, and severity from: {message}. Return JSON."
    extract_response = client.chat.completions.create(
        model=settings.GPT4O_MINI_MODEL,
        messages=[{"role": "user", "content": extract_prompt}],
        response_format={"type": "json_object"}
    )
    entities = json.loads(extract_response.choices[0].message.content)
    
    # 2. RAG Search
    context_chunks = await retrieve_context(message, "customer_issue", top_k=5)
    context_text = "\n".join([c["text"] for c in context_chunks])
    
    # 3. Generate Resolution
    res_prompt = f"Context:\n{context_text}\n\nIssue:\n{message}\n\nEntities: {entities}\n\nProvide a resolution if possible. If no clear resolution is found in context, state that clearly."
    res_response = client.chat.completions.create(
        model=settings.GPT4O_MODEL,
        messages=[
            {"role": "system", "content": CUSTOMER_SYSTEM_PROMPT},
            {"role": "user", "content": res_prompt}
        ]
    )
    reply = res_response.choices[0].message.content
    
    # 4. Confidence check
    from .intent_classifier import get_confidence_score
    confidence = await get_confidence_score(reply, message)
    
    if confidence < 0.8:
        # Create ticket
        severity = entities.get("severity", "P2")
        if severity not in ["P0", "P1", "P2"]: severity = "P2"
        
        ticket = await create_ticket(
            session_id=session_id,
            summary=f"Issue: {message[:100]}...",
            severity=severity
        )
        
        sla_times = {"P0": "2 hours", "P1": "4 hours", "P2": "24 hours"}
        sla = sla_times.get(severity, "24 hours")
        
        return {
            "reply": f"I couldn't find a direct resolution in our database. I've created a support ticket for you.\n\nTicket ID: {ticket.id}\nSeverity: {severity}\nEstimated Resolution Time: {sla}\n\nOur team will contact you shortly.",
            "intent": "CUSTOMER_ISSUE",
            "ticket_id": str(ticket.id)
        }
    
    return {
        "reply": f"{reply}\n\nDid this resolve your issue?",
        "intent": "CUSTOMER_ISSUE"
    }
