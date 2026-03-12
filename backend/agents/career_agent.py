import json
from openai import OpenAI
from backend.config import settings
from backend.rag.retriever import retrieve_context
from backend.utils.escalation import escalate_to_webhook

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


async def score_single_answer(answer: str, question: str) -> int:
    """Score a single interview answer using GPT-4o-mini."""
    prompt = f"""You are an expert technical interviewer at Rannlab Technologies.
Score the following interview answer out of 100 based on:
- Relevance to the question (30%)
- Depth and accuracy (40%)
- Communication clarity (30%)

Question: {question}
Answer: {answer}

Return ONLY a number between 0 and 100. No explanation."""
    
    response = client.chat.completions.create(
        model=settings.GPT4O_MINI_MODEL,
        messages=[{"role": "user", "content": prompt}]
    )
    try:
        return int(response.choices[0].message.content.strip())
    except ValueError:
        return 50  # safe fallback if GPT returns unexpected text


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

    # ── STAGE: CV RECEIVED, PARSE AND MATCH ──────────────────────────────────
    if candidate_data and candidate_data.get("state") == "AWAITING_CV":

        parse_prompt = f"""You are an HR assistant. Extract structured information from 
this candidate input: "{message}"
Return ONLY valid JSON with this exact structure:
{{
  "skills": ["skill1", "skill2"],
  "experience": ["role at company for X years"],
  "education": ["degree from university"],
  "summary": "2-sentence professional summary"
}}"""
        parse_response = client.chat.completions.create(
            model=settings.GPT4O_MODEL,
            messages=[{"role": "user", "content": parse_prompt}],
            response_format={"type": "json_object"}
        )
        profile = json.loads(parse_response.choices[0].message.content)

        # If profile is too empty to work with, ask again
        if not profile.get("skills") and not profile.get("experience"):
            return {
                "reply": (
                    "I received your file but couldn't extract enough details "
                    "from it. Could you paste a quick summary of your key skills "
                    "and work experience here? That will help me match you to "
                    "the right role at Rannlab."
                ),
                "intent": "CAREER",
                "state": "AWAITING_CV"
            }

        # Match against JDs in the knowledge base
        jd_context = await retrieve_context(message, "career", top_k=3)
        jd_text = "\n".join([c["text"] for c in jd_context])

        match_prompt = f"""Match this candidate profile:
{json.dumps(profile, indent=2)}

Against these job descriptions from Rannlab:
{jd_text}

Return ONLY the single most relevant job title (e.g. "Machine Learning Engineer").
No explanation, just the title."""
        match_response = client.chat.completions.create(
            model=settings.GPT4O_MODEL,
            messages=[{"role": "user", "content": match_prompt}]
        )
        role = match_response.choices[0].message.content.strip()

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
            final_score = round(sum(scores) / len(scores))
            department  = get_department_for_role(role)
            profile     = candidate_data.get("profile", {})

            # Save to database
            db = SessionLocal()
            try:
                new_candidate = Candidate(
                    session_id=session_id,
                    profile_json=profile,
                    interview_qa={
                        "questions": questions,
                        "answers":   answers,
                        "scores":    scores,
                        "final_score": final_score
                    },
                    score=final_score,
                    classified_role=role,
                    classified_dept=department
                )
                db.add(new_candidate)
                db.commit()
            finally:
                db.close()

            # PASS — escalate to HR
            if final_score >= 65:
                report = (
                    f"=== RANNLAB CANDIDATE REPORT ===\n"
                    f"Role:        {role}\n"
                    f"Department:  {department}\n"
                    f"Final Score: {final_score}/100\n"
                    f"Session ID:  {session_id}\n\n"
                    f"--- Profile ---\n{json.dumps(profile, indent=2)}\n\n"
                    f"--- Interview Q&A ---\n"
                    + "\n".join([
                        f"Q{i+1}: {questions[i]}\nA: {answers[i]}\nScore: {scores[i]}/100"
                        for i in range(len(questions))
                    ])
                )
                await escalate_to_webhook(report, "HR_RECRUITMENT", "medium")

                return {
                    "reply": (
                        f"🎉 Congratulations! You scored **{final_score}/100** — "
                        f"that's an excellent result!\n\n"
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
            weak_areas = [
                questions[i]
                for i, s in enumerate(scores)
                if s < 60
            ]
            feedback = (
                "\n".join([f"• {q}" for q in weak_areas])
                if weak_areas
                else "• Keep practicing general problem-solving and communication skills"
            )

            return {
                "reply": (
                    f"Thank you for completing the interview! You scored "
                    f"**{final_score}/100**.\n\n"
                    f"Unfortunately we won't be moving forward at this time, "
                    f"but here are areas to focus on for your next attempt:\n\n"
                    f"{feedback}\n\n"
                    f"We encourage you to apply again in 6 months. "
                    f"Best of luck on your journey! 💪"
                ),
                "intent": "CAREER",
                "state": "REJECTED"
            }

    # ── NO STATE — INITIAL INTENT DETECTION ──────────────────────────────────
    context_chunks = await retrieve_context(message, "career", top_k=5)
    context_text   = "\n".join([c["text"] for c in context_chunks])

    apply_check = client.chat.completions.create(
        model=settings.GPT4O_MINI_MODEL,
        messages=[{
            "role": "user",
            "content": (
                f"Does this message indicate the person wants to apply for a job "
                f"or join the company? Reply ONLY 'YES' or 'NO'.\n\nMessage: {message}"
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