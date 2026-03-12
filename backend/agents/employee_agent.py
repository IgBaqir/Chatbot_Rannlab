from openai import OpenAI
from backend.config import settings
from backend.rag.retriever import retrieve_context

EMPLOYEE_SYSTEM_PROMPT = """
You are a Rannlab Technologies Internal Employee Assistant. 
You provide department-specific information to employees.
Department context: {department}
Role: {role}
Onboarding Mode: {onboarding_mode}

Always tailor your answers based on the department and role. 
If onboarding_mode is True, provide extra guidance and welcoming tone.
"""

client = OpenAI(api_key=settings.OPENAI_API_KEY)

async def handle_employee_query(message: str, employee_info: dict) -> dict:
    """
    Handles internal employee queries with department context.
    """
    dept = employee_info.get("department", "general").lower()
    role = employee_info.get("role", "employee")
    onboarding = employee_info.get("onboarding_mode", False)
    
    # Map department to vector store
    domain_map = {
        "hr": "employee_hr",
        "bd": "employee_bd",
        "engineering": "employee_engineering"
    }
    domain = domain_map.get(dept, "employee_hr") # Default to HR for general
    
    # Retrieve context
    context_chunks = await retrieve_context(message, domain, top_k=5)
    context_text = "\n".join([c["text"] for c in context_chunks])
    
    # Generate response
    system_prompt = EMPLOYEE_SYSTEM_PROMPT.format(
        department=dept,
        role=role,
        onboarding_mode="Enabled" if onboarding else "Disabled"
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Context:\n{context_text}\n\nQuery: {message}"}
    ]
    
    try:
        response = client.chat.completions.create(
            model=settings.GPT4O_MODEL,
            messages=messages
        )
        reply = response.choices[0].message.content
        
        return {
            "reply": reply,
            "intent": "EMPLOYEE"
        }
    except Exception as e:
        print(f"Error in employee agent: {e}")
        return {"reply": "Internal error processing employee query.", "intent": "EMPLOYEE"}
