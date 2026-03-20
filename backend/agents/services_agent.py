from openai import OpenAI
from backend.config import settings
from backend.rag.retriever import retrieve_context
from backend.utils.escalation import escalate_to_webhook, log_ai_interest_to_crm
from backend.utils.pii_sanitizer import sanitize_user_message

SERVICES_SYSTEM_PROMPT = """
You are a Rannlab Technologies Services Assistant.
Answer customer queries about company products/services using the provided knowledge base context.
If the user mentions AI, machine learning, automation, LLM, or ChatGPT, you are in HIGH PRIORITY mode.
In HIGH PRIORITY mode:
- Proactively highlight Rannlab Technologies AI products.
- Always include a demo booking CTA at the end: 'Interested? Book a free AI demo at rannlab.io/ai-demo'

Be professional, helpful, and concise.
"""

client = OpenAI(api_key=settings.OPENAI_API_KEY)

async def handle_services_query(message: str, is_ai_priority: bool = False, session_id: str = None) -> dict:
    """
    Handles queries related to products and services.
    """
    # 0. PII Sanitization (security requirement)
    sanitized_message = sanitize_user_message(message)

    # 1. Retrieve context
    top_k = 8 if is_ai_priority else 5
    domain = "services_ai" if is_ai_priority else "services"

    context_chunks = await retrieve_context(message, domain, top_k=top_k)
    context_text = "\n".join([c["text"] for c in context_chunks])

    # 2. Log AI interest to CRM (PRD requirement)
    if is_ai_priority and session_id:
        await log_ai_interest_to_crm(session_id, sanitized_message, "AI_SERVICES")

    # 3. Generate response
    messages = [
        {"role": "system", "content": SERVICES_SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context_text}\n\nQuery: {sanitized_message}"}
    ]

    try:
        response = client.chat.completions.create(
            model=settings.GPT4O_MODEL,
            messages=messages
        )
        reply = response.choices[0].message.content

        # 4. Confidence check
        from .intent_classifier import get_confidence_score
        confidence = await get_confidence_score(reply, message)

        escalated = False
        if confidence < 0.75:
            # Escalate with enhanced payload (PRD requirement)
            context_summary = context_text[:500] if context_text else None
            urgency = "medium" if is_ai_priority else "low"

            ticket_ref = await escalate_to_webhook(
                message=message,
                category="SERVICES_ESCALATION",
                urgency=urgency,
                session_id=session_id,
                retrieved_context=context_summary,
                confidence=confidence,
                query=message
            )

            reply = f"I'm not completely sure about that. I've escalated this to a backend engineer (Ref: {ticket_ref}). In the meantime, here's what I found:\n\n{reply}"
            escalated = True

        return {
            "reply": reply,
            "intent": "SERVICES_AI" if is_ai_priority else "SERVICES",
            "escalated": escalated,
            "cta": "rannlab.io/ai-demo" if is_ai_priority else None
        }
    except Exception as e:
        print(f"Error in services agent: {e}")
        return {"reply": "I'm sorry, I'm having trouble processing your request. Please try again later.", "intent": "SERVICES"}
