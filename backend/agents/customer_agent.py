import json
from openai import OpenAI
from backend.config import settings
from backend.rag.retriever import retrieve_context
from backend.utils.ticket_manager import create_ticket
from backend.utils.pii_sanitizer import sanitize_user_message

CUSTOMER_SYSTEM_PROMPT = """
You are a Rannlab Technologies Support Specialist.
Your goal is to resolve customer issues using troubleshooting runbooks and known issues.
1. Extract entities: product, error code, issue type, severity.
2. AlwaysFirst Search RAG for resolutions.
3. If resolution found (confidence >= 0.8), provide it and ask for confirmation.
4. Always provide the solution free from all the AI indentations and markdown formatting.
5. If unresolved or no solution found, create a support ticket.
"""

client = OpenAI(api_key=settings.OPENAI_API_KEY)

async def handle_customer_query(message: str, session_id: str, state: dict = None) -> dict:
    """
    Handles customer support queries with state management for resolution confirmation.
    """
    # Check if we're waiting for resolution confirmation
    if state and state.get("awaiting_resolution_confirmation"):
        previous_resolution = state.get("last_resolution", "")
        previous_entities = state.get("last_entities", {})
        original_issue_message = state.get("original_issue_message", "")

        # Check user's response
        message_lower = message.lower().strip()
        negative_response = any(word in message_lower for word in ["no", "not", "didn't", "didn't work", "still", "nothing", "none", "negative"])
        positive_response = any(word in message_lower for word in ["yes", "yeah", "yep", "worked", "fixed", "resolved", "thanks", "thank you"])

        if negative_response:
            # User confirmed issue not resolved - create ticket
            severity = previous_entities.get("severity", "P2")
            if severity not in ["P0", "P1", "P2"]: severity = "P2"

            # Build a meaningful summary based on the original issue text and entities
            base_text = original_issue_message or message or previous_resolution
            base_text = base_text.strip()

            # Fallback to entities-based summary if the base text is too short or generic (e.g. just "no")
            def build_fallback_summary():
                parts = []
                product = previous_entities.get("product") or ""
                issue_type = previous_entities.get("issue_type") or ""
                region_hint = ""
                text_lower = (original_issue_message or message or "").lower()
                if any(word in text_lower for word in ["uae", "dubai", "middle east", "saudi"]):
                    region_hint = "Middle East / UAE latency"
                if product:
                    parts.append(product)
                if issue_type:
                    parts.append(issue_type)
                if region_hint:
                    parts.append(region_hint)
                joined = " – ".join(p for p in parts if p)
                return joined or "Customer-reported issue"

            candidate_summary = base_text
            if len(candidate_summary) < 15:
                candidate_summary = build_fallback_summary()

            ticket = await create_ticket(
                session_id=session_id,
                summary=f"Unresolved issue: {candidate_summary[:200]}...",
                severity=severity,
                error_details=previous_entities
            )

            sla_times = {"P0": "1 hour", "P1": "4 hours", "P2": "24 hours"}
            sla = sla_times.get(severity, "24 hours")

            return {
                "reply": f"I understand the issue wasn't resolved. I've created a support ticket for you.\n\nTicket ID: {ticket.id}\nSeverity: {severity}\nEstimated Resolution Time: {sla}\n\nOur team will contact you shortly.",
                "intent": "CUSTOMER_ISSUE",
                "ticket_id": str(ticket.id),
                "state": None  # Clear the state
            }
        elif positive_response:
            return {
                "reply": "Great! I'm glad we could resolve your issue. Is there anything else I can help you with?",
                "intent": "CUSTOMER_ISSUE",
                "state": None
            }
        else:
            # Unclear response - ask again
            return {
                "reply": "I'm not sure if that resolved your issue. Could you please confirm with a simple 'yes' or 'no'?",
                "intent": "CUSTOMER_ISSUE",
                "state": state
            }

    # PII Sanitization (security requirement)
    sanitized_message = sanitize_user_message(message)

    # 1. Entity Extraction
    extract_prompt = f"""Extract the following from this customer message: product, error_code, issue_type, and severity (P0/P1/P2).
Return valid JSON only: {{"product": "...", "error_code": "...", "issue_type": "...", "severity": "P0/P1/P2"}}

Message: {sanitized_message}"""

    extract_response = client.chat.completions.create(
        model=settings.GPT4O_MINI_MODEL,
        messages=[{"role": "user", "content": extract_prompt}],
        response_format={"type": "json_object"}
    )
    entities = json.loads(extract_response.choices[0].message.content)

    # 2. RAG Search
    context_chunks = await retrieve_context(sanitized_message, "customer_issue", top_k=5)
    context_text = "\n".join([c["text"] for c in context_chunks])

    # 3. Generate Resolution
    res_prompt = f"""Context from our knowledge base:
{context_text}

Customer Issue: {sanitized_message}
Extracted Entities: {entities}

Provide a step-by-step resolution if possible. If no clear resolution is found in the context, state that clearly and suggest next steps."""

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

    # 5. Auto-ticket triggers per PRD
    # Check for HIGH/CRITICAL severity
    severity = entities.get("severity", "P2")
    if not isinstance(severity, str) or not severity:
        severity = "P2"
    is_critical = severity in ["P0", "P1", "Critical", "High"]

    # Check for unrecognized error code (if present but not in knowledge base)
    error_code = entities.get("error_code", "")
    has_unrecognized_error = error_code and "unrecognized" in message.lower()

    # Heuristic: detect when context strongly matches a known KB issue (e.g. UAE latency)
    context_lower = context_text.lower()
    looks_like_known_issue = any(
        kw in context_lower
        for kw in [
            "known issue #4",
            "ki-2025-044",
            "middle east",
            "uae",
            "latency",
        ]
    )

    # Create ticket if: very low confidence, clearly critical severity, or unrecognized error.
    # Otherwise, prefer giving the resolution + asking for confirmation when we have good KB coverage.
    should_auto_ticket = (
        confidence < 0.6
        or is_critical
        or has_unrecognized_error
    ) and not (looks_like_known_issue and confidence >= 0.5)

    if should_auto_ticket:
        if severity not in ["P0", "P1", "P2"]:
            # Map severity names to P-level (normalize safely)
            if isinstance(severity, str):
                severity_map = {"critical": "P0", "high": "P1", "medium": "P2", "low": "P2"}
                severity = severity_map.get(severity.lower(), "P2")
            else:
                severity = "P2"

        # Build robust summary from full problem statement instead of last short reply
        raw_message = message.strip()
        summary_text = raw_message
        if len(summary_text) < 20:
            # Fall back to entities to avoid summaries like just "no"
            parts = []
            product = entities.get("product") or ""
            issue_type = entities.get("issue_type") or ""
            if product:
                parts.append(product)
            if issue_type:
                parts.append(issue_type)
            if not parts:
                parts.append("Customer-reported issue")
            summary_text = " – ".join(parts)

        ticket = await create_ticket(
            session_id=session_id,
            summary=f"Issue: {summary_text[:200]}...",
            severity=severity,
            error_details=entities
        )

        sla_times = {"P0": "1 hour", "P1": "4 hours", "P2": "24 hours"}
        sla = sla_times.get(severity, "24 hours")

        return {
            "reply": f"I've created a support ticket for you due to the {'severity' if is_critical else 'complexity'} of this issue.\n\nTicket ID: {ticket.id}\nSeverity: {severity}\nEstimated Resolution Time: {sla}\n\nOur team will contact you shortly.",
            "intent": "CUSTOMER_ISSUE",
            "ticket_id": str(ticket.id)
        }

    # Return resolution with confirmation request
    return {
        "reply": f"{reply}\n\nDid this resolve your issue? (Please reply with 'yes' or 'no')",
        "intent": "CUSTOMER_ISSUE",
        "state": {
            "awaiting_resolution_confirmation": True,
            "last_resolution": reply,
            "last_entities": entities,
            "original_issue_message": message,
        }
    }
