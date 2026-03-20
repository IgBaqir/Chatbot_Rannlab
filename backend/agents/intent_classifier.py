import json
from openai import OpenAI
from backend.config import settings
from backend.utils.pii_sanitizer import sanitize_user_message

INTENT_CLASSIFIER_PROMPT = """
Classify the user message into exactly one intent from: 
[SERVICES, SERVICES_AI, CAREER, CUSTOMER_ISSUE, EMPLOYEE]. 

Return ONLY valid JSON:
{
  "intent": "INTENT_NAME", 
  "confidence": 0.0-1.0, 
  "entities": [], 
  "urgency": "low|medium|high"
}

Keywords for SERVICES_AI: AI, machine learning, automation, LLM, ChatGPT, ML, NLP, chatbot, GPT.
Keywords for EMPLOYEE: onboarding, HR, bd, engineering (internal employee queries).
Keywords for CAREER: join, job, hiring, application, CV, resume.
Keywords for CUSTOMER_ISSUE: problem, issue, error, bug, support, ticket.
Keywords for SERVICES: products, pricing, features (non-AI).
"""

client = OpenAI(api_key=settings.OPENAI_API_KEY)

async def classify_intent(message: str) -> dict:
    """
    Classifies the user message into one of the 5 intents using GPT-4o-mini.
    """
    # PII Sanitization (security requirement)
    sanitized_message = sanitize_user_message(message)

    try:
        response = client.chat.completions.create(
            model=settings.GPT4O_MINI_MODEL,
            messages=[
                {"role": "system", "content": INTENT_CLASSIFIER_PROMPT},
                {"role": "user", "content": sanitized_message}
            ],
            response_format={"type": "json_object"}
        )
        
        intent_data = json.loads(response.choices[0].message.content)
        return intent_data
    except Exception as e:
        print(f"Error classifying intent: {e}")
        return {
            "intent": "SERVICES",
            "confidence": 0.5,
            "entities": [],
            "urgency": "low"
        }

async def get_confidence_score(answer: str, query: str) -> float:
    """
    Gets a confidence score for the generated answer.
    """
    try:
        prompt = f"On a scale of 0.0 to 1.0, how confident are you that the above answer fully and accurately resolves the user query? Reply with only a number.\n\nQuery: {query}\nAnswer: {answer}"
        response = client.chat.completions.create(
            model=settings.GPT4O_MINI_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful AI assistant that evaluates answer quality."},
                {"role": "user", "content": prompt}
            ]
        )
        
        score_str = response.choices[0].message.content.strip()
        return float(score_str)
    except Exception as e:
        print(f"Error getting confidence score: {e}")
        return 0.8  # Default fallback
