import json
from openai import OpenAI
from backend.config import settings
from backend.rag.retriever import retrieve_context
from backend.utils.escalation import escalate_to_webhook
from backend.utils.pii_sanitizer import sanitize_user_message

CAREER_SYSTEM_PROMPT = """
You are Rannlab's Recruitment AI Assistant.
You guide candidates through the hiring process professionally and warmly.
Always speak on behalf of Rannlab Technologies.
Be encouraging, clear, and concise in all responses.
"""

# Role → Department mapping
ROLE_DEPARTMENT_MAP = {
    "machine learning engineer":  "AI & Data",
    "ml engineer":                "AI & Data",
    "data analyst":               "AI & Data",
    "backend engineer":           "Engineering",
    "software engineer":          "Engineering",
    "frontend engineer":          "Engineering",
    "business development":       "Business Development",
    "bd executive":               "Business Development",
    "sales":                      "Business Development",
    "product manager":            "Product",
    "hr":                         "People & HR",
    "designer":                   "Design",
}

# Role-specific interview questions
ROLE_QUESTIONS = {
    "machine learning engineer": [
        "Explain what RAG (Retrieval-Augmented Generation) is and when you would use it over fine-tuning.",
        "Walk me through how you would design a semantic search system for 1 million documents.",
        "Your model accuracy is dropping in production over time. What is this called and how do you fix it?",
        "What is the difference between precision and recall? When would you prioritize recall?",
        "Describe an end-to-end ML project you built. What was the biggest challenge you faced?"
    ],
    "backend engineer": [
        "How would you design an API endpoint to handle 10,000 requests per second?",
        "Explain the difference between SQL and NoSQL. When would you choose each?",
        "What is the difference between authentication and authorization? How does JWT handle both?",
        "How does async/await work in Python FastAPI? Why is it important for performance?",
        "Describe a production bug you debugged. What was your process?"
    ],
    "business development": [
        "Walk me through how you would prospect and qualify a new enterprise lead from scratch.",
        "A prospect says they already use a competitor and are happy. How do you respond?",
        "Tell me about the largest deal you have closed. What was your process?",
        "You are 70% to quota with 2 weeks left in the quarter. What do you do?",
        "How do you build rapport with a C-level executive in the first 5 minutes of a call?"
    ],
    "data analyst": [
        "How would you find duplicate records in a large SQL table efficiently?",
        "Explain the difference between a LEFT JOIN and an INNER JOIN with an example.",
        "A business stakeholder says the numbers in your dashboard look wrong. How do you investigate?",
        "How would you visualize month-over-month revenue growth for a non-technical audience?",
        "Describe a data project where your analysis directly influenced a business decision."
    ],
    "product manager": [
        "How do you decide what to build next when you have 10 feature requests and limited engineering capacity?",
        "Walk me through how you write a PRD. What sections do you always include?",
        "A key metric drops 20% overnight. How do you investigate and respond?",
        "How do you handle disagreement between engineering and design on a feature?",
        "Describe a product you shipped from scratch. What would you do differently?"
    ],
    "default": [
        "Tell me about yourself and why you want to join Rannlab.",
        "What is your biggest professional achievement in the last 2 years?",
        "Describe a time you handled a challenging situation at work. What was the outcome?",
        "Where do you see yourself professionally in 3 years?",
        "What makes you the right fit for this role at Rannlab?"
    ]
}

client = OpenAI(api_key=settings.OPENAI_API_KEY)

from backend.database import SessionLocal, Candidate


def get_questions_for_role(role: str) -> list:
    """Return the question list for the matched role."""
    role_lower = role.lower()
    for key in ROLE_QUESTIONS:
        if key in role_lower:
            return ROLE_QUESTIONS[key]
    return ROLE_QUESTIONS["default"]


def get_department_for_role(role: str) -> str:
    """Map role name to department."""
    role_lower = role.lower()
    for key, dept in ROLE_DEPARTMENT_MAP.items():
        if key in role_lower:
            return dept
    return "General"


async def score_single_answer(answer: str, question: str) -> dict:
    """
    Score a single interview answer using GPT-4o-mini with weighted rubric per PRD:
    - Technical Knowledge: 40%
    - Communication Clarity: 20%
    - Problem-Solving: 25%
    - Cultural Fit Signals: 15%
    Returns dict with individual scores and final weighted score.
    """
    prompt = f"""You are an expert technical interviewer at Rannlab Technologies.

Score the following interview answer in FOUR categories (0-100 each):

1. Technical Knowledge: Depth, accuracy, and relevance of technical content
2. Communication Clarity: How well-expressed and coherent the answer is
3. Problem-Solving: Reasoning, logic, and approach demonstrated
4. Cultural Fit: Alignment with company values (collaboration, growth mindset, etc.)

Question: {question}

Answer: {answer}

Return ONLY valid JSON in this exact format:
{{
  "technical": <score 0-100>,
  "communication": <score 0-100>,
  "problem_solving": <score 0-100>,
  "cultural_fit": <score 0-100>
}}"""

    response = client.chat.completions.create(
        model=settings.GPT4O_MINI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )

    try:
        scores = json.loads(response.choices[0].message.content)

        # Calculate weighted final score per PRD
        final_score = round(
            scores.get("technical", 0) * 0.40 +
            scores.get("communication", 0) * 0.20 +
            scores.get("problem_solving", 0) * 0.25 +
            scores.get("cultural_fit", 0) * 0.15
        )

        return {
            "technical": scores.get("technical", 0),
            "communication": scores.get("communication", 0),
            "problem_solving": scores.get("problem_solving", 0),
            "cultural_fit": scores.get("cultural_fit", 0),
            "final_score": final_score
        }
    except (json.JSONDecodeError, ValueError, KeyError) as e:
        print(f"Error parsing score response: {e}")
        return {
            "technical": 50,
            "communication": 50,
            "problem_solving": 50,
            "cultural_fit": 50,
            "final_score": 50
        }


def classify_seniority(profile: dict, scores: list) -> str:
    """
    Classify candidate seniority level (Junior, Mid, Senior) based on
    experience in profile and interview performance.
    """
    # Extract experience info
    experience_text = " ".join(profile.get("experience", [])).lower()

    # Count years of experience mentioned
    import re
    year_matches = re.findall(r'(\d+)\+?\s*years?', experience_text)
    total_years = sum(int(m) for m in year_matches) if year_matches else 0

    # Calculate average score
    if scores:
        avg_score = sum(s.get("final_score", 0) for s in scores) / len(scores)
    else:
        avg_score = 50

    # Seniority logic
    if total_years >= 7 or avg_score >= 85:
        return "Senior"
    elif total_years >= 3 or avg_score >= 70:
        return "Mid-Level"
    else:
        return "Junior"


async def handle_career_query(
    message: str,
    session_id: str,
    candidate_data: dict = None
) -> dict:
    """
    Handles the full career pipeline:
    No state       → detect intent → ask for CV
    AWAITING_CV    → parse profile → match role → start interview
    INTERVIEW_START → confirm readiness → ask Q1
    INTERVIEW_Q{n} → score answer → ask next question or finalize
    COMPLETED / REJECTED → terminal states
    """

    # PII Sanitization (security requirement)
    # Note: For CV parsing, we need to be careful not to sanitize the actual CV content
    # Only sanitize conversational messages
    sanitized_message = sanitize_user_message(message)

    # ── STAGE: CV RECEIVED, PARSE AND MATCH ──────────────────────────────────
    if candidate_data and candidate_data.get("state") == "AWAITING_CV":

        # Get job descriptions for context
        jd_context = await retrieve_context(sanitized_message, "career", top_k=3)
        jd_text = "\n".join([c["text"] for c in jd_context])

        # Combine parsing and matching into ONE API call for speed
        combined_prompt = f"""You are an HR assistant for Rannlab Technologies.

TASK 1 - Extract from this CV/resume text:
"{message[:3000]}"  (truncated if too long)

TASK 2 - Match against these job descriptions:
{jd_text[:1500]}

Return ONLY valid JSON with this exact structure:
{{
  "skills": ["skill1", "skill2"],
  "experience": ["role at company for X years"],
  "education": ["degree from university"],
  "summary": "2-sentence professional summary",
  "matched_role": "Job title that best fits (e.g. Machine Learning Engineer, Backend Engineer, Business Development, etc.)"
}}

If you can't extract enough info, set matched_role to "UNKNOWN" and leave arrays empty."""
        print("🔍 Calling OpenAI API for CV parsing and matching...")
        combined_response = client.chat.completions.create(
            model=settings.GPT4O_MINI_MODEL,  # Use faster model
            messages=[{"role": "user", "content": combined_prompt}],
            response_format={"type": "json_object"},
            timeout=30.0  # 30 second timeout
        )
        result = json.loads(combined_response.choices[0].message.content)
        print(f"✅ API response received: {result.get('matched_role', 'UNKNOWN')}")

        profile = {
            "skills": result.get("skills", []),
            "experience": result.get("experience", []),
            "education": result.get("education", []),
            "summary": result.get("summary", "")
        }
        role = result.get("matched_role", "UNKNOWN")

        # If no role matched or profile is empty, ask for more info
        if role == "UNKNOWN" or (not profile.get("skills") and not profile.get("experience")):
            return {
                "reply": (
                    "I received your file but couldn't extract enough details. "
                    "Could you paste a quick summary of your key skills and work experience? "
                    "This will help me match you to the right role at Rannlab."
                ),
                "intent": "CAREER",
                "state": "AWAITING_CV"
            }

        return {
            "reply": (
                f"Great profile! Based on your background, you look like a strong "
                f"fit for the **{role}** position at Rannlab. 🎯\n\n"
                f"I'd like to conduct a short 5-question interview to assess your "
                f"fit. It should take about 10 minutes.\n\nAre you ready to begin?"
            ),
            "intent": "CAREER",
            "state": "INTERVIEW_START",
            "role": role,
            "profile": profile,
            "questions": get_questions_for_role(role),
            "answers": [],
            "scores": []
        }

    # ── STAGE: WAITING FOR CANDIDATE TO CONFIRM READINESS ────────────────────
    if candidate_data and candidate_data.get("state") == "INTERVIEW_START":
        positive = ["yes", "ok", "sure", "ready", "let's go", "yep", "yeah", 
                    "go ahead", "start", "begin"]
        if any(word in message.lower() for word in positive):
            questions = candidate_data.get("questions", get_questions_for_role("default"))
            return {
                "reply": f"Perfect! Let's begin. 🚀\n\n**Question 1 of 5:**\n{questions[0]}",
                "intent": "CAREER",
                "state": "INTERVIEW_Q1",
                "role": candidate_data.get("role"),
                "profile": candidate_data.get("profile"),
                "questions": questions,
                "answers": [],
                "scores": []
            }
        else:
            return {
                "reply": (
                    "No problem! Take your time. Just say 'ready' whenever "
                    "you'd like to start the interview. 😊"
                ),
                "intent": "CAREER",
                "state": "INTERVIEW_START",
                "role": candidate_data.get("role"),
                "profile": candidate_data.get("profile"),
                "questions": candidate_data.get("questions"),
                "answers": [],
                "scores": []
            }

    # ── STAGE: INTERVIEW IN PROGRESS (Q1 through Q5) ─────────────────────────
    for q_num in range(1, 6):
        if candidate_data and candidate_data.get("state") == f"INTERVIEW_Q{q_num}":

            questions = candidate_data.get("questions", [])
            answers   = candidate_data.get("answers", [])
            scores    = candidate_data.get("scores", [])
            role      = candidate_data.get("role", "")

            # Score the answer that just came in
            current_question = questions[q_num - 1]
            answer_score = await score_single_answer(message, current_question)

            answers.append(message)
            scores.append(answer_score)

            # If more questions remain, ask the next one
            if q_num < 5:
                next_q = questions[q_num]  # q_num is 1-indexed so this is next
                return {
                    "reply": (
                        f"Got it, thank you! ✅\n\n"
                        f"**Question {q_num + 1} of 5:**\n{next_q}"
                    ),
                    "intent": "CAREER",
                    "state": f"INTERVIEW_Q{q_num + 1}",
                    "role": role,
                    "profile": candidate_data.get("profile"),
                    "questions": questions,
                    "answers": answers,
                    "scores": scores
                }

            # ── ALL 5 QUESTIONS ANSWERED — FINALIZE ──────────────────────────
            # Calculate weighted average from dict scores
            final_score = round(sum(s.get("final_score", 0) for s in scores) / len(scores))
            department  = get_department_for_role(role)
            profile     = candidate_data.get("profile", {})

            # Classify seniority level
            seniority   = classify_seniority(profile, scores)

            # Save to database with seniority
            db = SessionLocal()
            try:
                new_candidate = Candidate(
                    session_id=session_id,
                    profile_json=profile,
                    interview_qa={
                        "questions": questions,
                        "answers":   answers,
                        "scores":    scores,
                        "final_score": final_score,
                        "seniority": seniority
                    },
                    score=final_score,
                    classified_role=role,
                    classified_dept=department,
                    classified_seniority=seniority
                )
                db.add(new_candidate)
                db.commit()
            finally:
                db.close()

            # PASS — escalate to HR
            if final_score >= 65:
                # Build detailed breakdown report
                score_breakdown = "\n".join([
                    f"Q{i+1}: {questions[i][:60]}...\n"
                    f"  Technical: {scores[i].get('technical', 0)}/100, "
                    f"Communication: {scores[i].get('communication', 0)}/100, "
                    f"Problem-Solving: {scores[i].get('problem_solving', 0)}/100, "
                    f"Cultural Fit: {scores[i].get('cultural_fit', 0)}/100"
                    for i in range(len(questions))
                ])

                report = (
                    f"=== RANNLAB CANDIDATE REPORT ===\n"
                    f"Role:        {role}\n"
                    f"Department:  {department}\n"
                    f"Seniority:   {seniority}\n"
                    f"Final Score: {final_score}/100\n"
                    f"Session ID:  {session_id}\n\n"
                    f"--- Profile ---\n{json.dumps(profile, indent=2)}\n\n"
                    f"--- Interview Breakdown ---\n{score_breakdown}"
                )
                await escalate_to_webhook(report, "HR_RECRUITMENT", "medium")

                return {
                    "reply": (
                        f"🎉 Congratulations! You scored **{final_score}/100** — "
                        f"that's an excellent result!\n\n"
                        f"Based on your background and interview performance, "
                        f"we've classified you as a **{seniority}** level candidate.\n\n"
                        f"I've forwarded your full interview report to Rannlab's "
                        f"HR team for the **{role}** role in the **{department}** "
                        f"department. You can expect to hear from us within "
                        f"3-5 business days.\n\n"
                        f"Thank you for your time and best of luck! 🚀"
                    ),
                    "intent": "CAREER",
                    "state": "COMPLETED"
                }

            # FAIL — polite rejection with per-question feedback
            # Find weak areas based on category scores < 60
            weak_categories = set()
            for s in scores:
                for cat, score in s.items():
                    if cat != "final_score" and score < 60:
                        weak_categories.add(cat.replace("_", " ").title())

            weak_areas_msg = (
                "\n".join([f"• {cat}" for cat in weak_categories])
                if weak_categories
                else "• Keep practicing general problem-solving and communication skills"
            )

            return {
                "reply": (
                    f"Thank you for completing the interview! You scored "
                    f"**{final_score}/100**.\n\n"
                    f"Unfortunately we won't be moving forward at this time, "
                    f"but here are areas to focus on for your next attempt:\n\n"
                    f"{weak_areas_msg}\n\n"
                    f"We encourage you to apply again in 6 months. "
                    f"Best of luck on your journey! 💪"
                ),
                "intent": "CAREER",
                "state": "REJECTED"
            }

    # ── NO STATE — INITIAL INTENT DETECTION ──────────────────────────────────
    context_chunks = await retrieve_context(sanitized_message, "career", top_k=5)
    context_text   = "\n".join([c["text"] for c in context_chunks])

    apply_check = client.chat.completions.create(
        model=settings.GPT4O_MINI_MODEL,
        messages=[{
            "role": "user",
            "content": (
                f"Does this message indicate the person wants to apply for a job "
                f"or join the company? Reply ONLY 'YES' or 'NO'.\n\nMessage: {sanitized_message}"
            )
        }]
    )
    is_applying = apply_check.choices[0].message.content.strip().upper() == "YES"

    if is_applying:
        return {
            "reply": (
                "We're thrilled you're interested in joining Rannlab! 🎉\n\n"
                "To get started, please upload your CV (PDF) or paste your "
                "LinkedIn profile URL. I'll match you to the best open role "
                "and guide you through the process."
            ),
            "intent": "CAREER",
            "state": "AWAITING_CV"
        }

    # General career question — answer from knowledge base
    ans_response = client.chat.completions.create(
        model=settings.GPT4O_MODEL,
        messages=[
            {"role": "system", "content": CAREER_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Context from Rannlab's career knowledge base:\n{context_text}\n\n"
                    f"Question: {message}\n\n"
                    f"Answer professionally. If the answer isn't in the context, "
                    f"invite them to apply or reach out to careers@rannlab.com"
                )
            }
        ]
    )
    return {
        "reply": ans_response.choices[0].message.content,
        "intent": "CAREER"
    }