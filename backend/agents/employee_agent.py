from openai import OpenAI
from backend.config import settings
from backend.rag.retriever import retrieve_context
from backend.utils.pii_sanitizer import sanitize_user_message

EMPLOYEE_SYSTEM_PROMPT = """
You are a Rannlab Technologies Internal Employee Assistant.
You provide department-specific information to employees.
Department: {department}
Role: {role}
Seniority: {seniority}
Onboarding Mode: {onboarding_mode}

Always tailor your answers based on the department, role, and seniority level.
- For Junior employees: provide more detailed explanations and guidance
- For Mid-level employees: balanced responses with some context
- For Senior employees: concise responses, high-level overview
If onboarding_mode is True, provide extra guidance, welcoming tone, and proactively share helpful resources.
"""

ONBOARDING_GUIDANCE = """
🎉 Welcome to Rannlab Technologies!

Here are some quick resources to help you get started:

📋 First-Week Checklist:
• Complete your profile in the HR portal
• Set up your email and Slack account
• Review the company handbook
• Schedule intro meetings with your team
• Complete mandatory compliance training

👥 Key Contacts:
• HR: hr@rannlab.com
• IT Support: it@rannlab.com
• Your manager: Contact for onboarding plan

"""

client = OpenAI(api_key=settings.OPENAI_API_KEY)

async def handle_employee_query(message: str, employee_info: dict) -> dict:
    """
    Handles internal employee queries with department context.
    """
    dept = employee_info.get("department", "general").lower()
    role = employee_info.get("role", "employee")
    seniority = employee_info.get("seniority", "individual-contributor").lower()
    onboarding = employee_info.get("onboarding_mode", False)
    name = employee_info.get("name", "Colleague")

    # PII Sanitization (security requirement)
    sanitized_message = sanitize_user_message(message)

    # Map department to vector store (now includes Product and Finance)
    domain_map = {
        "hr": "employee_hr",
        "bd": "employee_bd",
        "business development": "employee_bd",
        "engineering": "employee_engineering",
        "product": "employee_product",
        "finance": "employee_finance",
        "financial": "employee_finance"
    }
    domain = domain_map.get(dept, "employee_hr")  # Default to HR for general

    # Retrieve context
    context_chunks = await retrieve_context(sanitized_message, domain, top_k=5)
    context_text = "\n".join([c["text"] for c in context_chunks])

    # Generate response
    system_prompt = EMPLOYEE_SYSTEM_PROMPT.format(
        department=dept.title(),
        role=role,
        seniority=seniority.title(),
        onboarding_mode="Enabled" if onboarding else "Disabled"
    )

    # For onboarding mode, prepend helpful guidance on first query
    user_content = f"Context:\n{context_text}\n\nQuery: {sanitized_message}"
    if onboarding and sanitized_message.lower() in ["hello", "hi", "hey", "help", "start"]:
        user_content = f"{ONBOARDING_GUIDANCE}\n\n{user_content}"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content}
    ]

    try:
        response = client.chat.completions.create(
            model=settings.GPT4O_MODEL,
            messages=messages
        )
        reply = response.choices[0].message.content

        # Personalize greeting for onboarding
        if onboarding:
            reply = f"Hi {name}! 👋\n\n{reply}"

        return {
            "reply": reply,
            "intent": "EMPLOYEE"
        }
    except Exception as e:
        print(f"Error in employee agent: {e}")
        return {"reply": "Internal error processing employee query.", "intent": "EMPLOYEE"}
