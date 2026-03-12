from openai import OpenAI
from backend.config import settings
from backend.rag.retriever import retrieve_context
from backend.utils.escalation import escalate_to_webhook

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

async def handle_services_query(message: str, is_ai_priority: bool = False) -> dict:
    """
    Handles queries related to products and services.
    """
    # 1. Retrieve context
    top_k = 8 if is_ai_priority else 5
    domain = "services_ai" if is_ai_priority else "services"
    
    context_chunks = await retrieve_context(message, domain, top_k=top_k)
    context_text = "\n".join([c["text"] for c in context_chunks])
    
    # 2. Generate response
    messages = [
        {"role": "system", "content": SERVICES_SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context_text}\n\nQuery: {message}"}
    ]
    
    try:
        response = client.chat.completions.create(
            model=settings.GPT4O_MODEL,
            messages=messages
        )
        reply = response.choices[0].message.content
        
        # 3. Confidence check (simulated or real)
        from .intent_classifier import get_confidence_score
        confidence = await get_confidence_score(reply, message)
        
        escalated = False
        if confidence < 0.75:
            # Escalate
            ticket_ref = await escalate_to_webhook(message, "SERVICES_ESCALATION", "low")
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
