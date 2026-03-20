import os
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, Body, Header, UploadFile, File, Form
import fitz  # PyMuPDF
import io
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
import pathlib

from backend.database import get_db, init_db, Conversation, Ticket, Candidate
from backend.auth import verify_token, create_access_token, verify_admin_credentials, create_admin_token, get_admin_user
from backend.agents.intent_classifier import classify_intent
from backend.agents.services_agent import handle_services_query
from backend.agents.career_agent import handle_career_query
from backend.agents.customer_agent import handle_customer_query
from backend.agents.employee_agent import handle_employee_query
from backend.utils.ticket_manager import get_ticket_by_id, update_ticket

# Create uploads directory (absolute path to backend/uploads/cvs)
BACKEND_DIR = pathlib.Path(__file__).parent
UPLOAD_DIR = BACKEND_DIR / "uploads" / "cvs"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Rannlab Technologies Enterprise Chatbot")

@app.get("/")
async def root():
    """
    Root endpoint with API information.
    """
    from fastapi.responses import HTMLResponse
    return HTMLResponse(content="""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Rannlab Technologies - Enterprise Chatbot API</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 min-h-screen text-white">
    <div class="container mx-auto px-6 py-16">
        <div class="max-w-3xl mx-auto text-center">
            <h1 class="text-5xl font-bold mb-4 bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
                Rannlab Technologies
            </h1>
            <p class="text-2xl text-slate-300 mb-8">Enterprise AI Chatbot API</p>
            <p class="text-slate-400 mb-12">Multi-domain intelligent assistant powered by GPT-4o & LangChain RAG</p>

            <div class="grid md:grid-cols-2 gap-6 text-left mb-12">
                <a href="/docs" class="bg-slate-800/50 hover:bg-slate-700/50 border border-slate-700 rounded-xl p-6 transition-all hover:scale-105">
                    <h3 class="text-xl font-semibold text-blue-400 mb-2">📚 API Documentation</h3>
                    <p class="text-slate-400">Interactive Swagger UI docs</p>
                </a>
                <a href="http://localhost:5173" target="_blank" class="bg-slate-800/50 hover:bg-slate-700/50 border border-slate-700 rounded-xl p-6 transition-all hover:scale-105">
                    <h3 class="text-xl font-semibold text-purple-400 mb-2">💬 Chat Interface</h3>
                    <p class="text-slate-400">Full frontend chatbot UI</p>
                </a>
            </div>

            <h2 class="text-xl font-semibold mb-4 text-slate-300">Supported Domains</h2>
            <div class="grid grid-cols-2 md:grid-cols-3 gap-4 text-sm text-slate-400">
                <div class="bg-slate-800/30 rounded-lg p-3">🏢 Services</div>
                <div class="bg-slate-800/30 rounded-lg p-3">🤖 AI Services</div>
                <div class="bg-slate-800/30 rounded-lg p-3">💼 Careers</div>
                <div class="bg-slate-800/30 rounded-lg p-3">🎧 Customer Support</div>
                <div class="bg-slate-800/30 rounded-lg p-3">👥 Employee Portal</div>
            </div>
        </div>
    </div>
</body>
</html>
    """)

@app.post("/api/mock-token")
async def get_mock_token(details: dict = Body(None)):
    """
    Returns a mock JWT for testing employee flow.
    """
    mock_payload = {
        "employee_id": "EMP123",
        "name": details.get("email", "Test Employee").split("@")[0] if details else "Test Employee",
        "department": details.get("department", "HR") if details else "HR",
        "role": details.get("role", "Manager") if details else "Manager",
        "seniority": details.get("seniority", "Mid-Level") if details else "Mid-Level",
        "onboarding_mode": details.get("onboarding_mode", True) if details else True
    }
    token = create_access_token(mock_payload)
    return {"token": token}

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:5175"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    session_id: str
    domain: Optional[str] = None
    user_token: Optional[str] = None
    candidate_data: Optional[dict] = None

class AdminLoginRequest(BaseModel):
    email: str
    password: str

class TicketUpdateRequest(BaseModel):
    status: Optional[str] = None  # Open, In Progress, Resolved, Closed
    resolution: Optional[str] = None
    assigned_to: Optional[str] = None

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Main entry point for all chat interactions.
    """
    message = request.message
    session_id = request.session_id
    user_token = request.user_token
    candidate_data = request.candidate_data

    # 1. Intent Classification
    # If a domain is explicitly passed from the frontend (Role Selection), use it.
    if request.domain:
        intent = request.domain.upper()
        # When in Services flow, detect AI-related queries (hot topic for admin dashboard)
        if intent == "SERVICES":
            msg_lower = message.lower()
            ai_keywords = ["ai", "machine learning", "ml", "automation", "llm", "chatgpt", "gpt", "nlp", "chatbot"]
            if any(kw in msg_lower for kw in ai_keywords):
                intent = "SERVICES_AI"
    # If we have candidate_data (must be dict with state), we are likely in a Career flow.
    elif candidate_data and isinstance(candidate_data, dict) and candidate_data.get("state"):
        intent = "CAREER"
    else:
        intent_data = await classify_intent(message)
        intent = intent_data.get("intent", "SERVICES")

    # 2. For Career domain, reconstruct state from database if candidate_data not provided or invalid
    if intent == "CAREER":
        if not candidate_data or not isinstance(candidate_data, dict):
            candidate_data = None
    if intent == "CAREER" and not candidate_data:
        # Look for the most recent career conversation for this session
        last_conv = db.query(Conversation).filter(
            Conversation.session_id == session_id,
            Conversation.domain == "CAREER"
        ).order_by(Conversation.created_at.desc()).first()

        if last_conv and last_conv.state_data:
            # Extract relevant state fields from stored state_data
            state_dict = last_conv.state_data if isinstance(last_conv.state_data, dict) else {}
            candidate_data = {
                "state": state_dict.get("state"),
                "role": state_dict.get("role"),
                "profile": state_dict.get("profile"),
                "questions": state_dict.get("questions"),
                "answers": state_dict.get("answers"),
                "scores": state_dict.get("scores")
            }

    # 2b. For Customer Issue domain, reconstruct state from database
    customer_state = None
    if intent == "CUSTOMER_ISSUE":
        last_conv = db.query(Conversation).filter(
            Conversation.session_id == session_id,
            Conversation.domain == "CUSTOMER_ISSUE"
        ).order_by(Conversation.created_at.desc()).first()

        if last_conv and last_conv.state_data:
            state_dict = last_conv.state_data if isinstance(last_conv.state_data, dict) else {}
            customer_state = state_dict

    response_data = {"reply": "", "intent": intent}

    # 3. Route to correct agent
    employee_info = None
    if intent == "EMPLOYEE":
        if not user_token:
            # Fallback to services if no token, but explain why
            response_data = await handle_services_query(message, False, session_id)
            response_data["reply"] = "It looks like you're asking an internal employee question. I need you to be logged in to answer that. For now, here's what I can tell you from our public services:\n\n" + response_data["reply"]
        else:
            try:
                employee_info = verify_token(user_token)
                response_data = await handle_employee_query(message, employee_info)
            except Exception as e:
                print(f"Auth error: {e}")
                raise HTTPException(status_code=401, detail="Invalid employee token")
        
    elif intent == "CAREER":
        response_data = await handle_career_query(message, session_id, candidate_data)
        
    elif intent == "CUSTOMER_ISSUE":
        response_data = await handle_customer_query(message, session_id, customer_state)
        
    elif intent == "SERVICES_AI" or intent == "SERVICES":
        is_ai_priority = intent == "SERVICES_AI"
        response_data = await handle_services_query(message, is_ai_priority, session_id)

    else:
        # Default fallback to services
        response_data = await handle_services_query(message, False, session_id)

    # 3. Store conversation (include employee_info for EMPLOYEE so admin can identify who asked)
    state_to_store = dict(response_data)
    if employee_info and intent == "EMPLOYEE":
        state_to_store["employee_id"] = employee_info.get("employee_id")
        state_to_store["employee_name"] = employee_info.get("name")
        state_to_store["employee_department"] = employee_info.get("department")
        state_to_store["employee_role"] = employee_info.get("role")
    new_conv = Conversation(
        session_id=session_id,
        domain=intent,
        messages=[{"role": "user", "content": message}, {"role": "assistant", "content": response_data["reply"]}],
        state_data=state_to_store
    )
    db.add(new_conv)
    db.commit()
    
    return response_data

@app.post("/api/upload")
async def upload_endpoint(
    file: UploadFile = File(...),
    session_id: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Endpoint to handle PDF uploads, save them, and parse using PyMuPDF.
    """
    import time
    start_time = time.time()

    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Generate unique filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{session_id[:8]}_{file.filename}"
    file_path = UPLOAD_DIR / safe_filename

    try:
        print(f"📥 Upload started: {file.filename}")
        # Read PDF content
        content = await file.read()
        print(f"📥 File read: {len(content)} bytes")

        # Check if file is too small (likely not a real PDF)
        if len(content) < 100:
            return {
                "reply": "⚠️ The file you uploaded appears to be empty or too small. Please upload a valid CV/resume in PDF format, or paste your qualifications directly in the chat.",
                "intent": "CAREER",
                "state": "AWAITING_CV",
                "error": "file_too_small"
            }

        # Save the PDF file to disk
        with open(file_path, "wb") as f:
            f.write(content)
        print(f"✅ CV saved to: {file_path} ({time.time()-start_time:.2f}s)")

        pdf_document = fitz.open(stream=io.BytesIO(content), filetype="pdf")

        # Check if PDF has any pages
        if pdf_document.page_count == 0:
            pdf_document.close()
            return {
                "reply": "⚠️ The PDF you uploaded doesn't appear to have any pages. Please upload a valid CV/resume, or paste your qualifications directly in the chat.",
                "intent": "CAREER",
                "state": "AWAITING_CV",
                "error": "no_pages"
            }

        text = ""
        for page in pdf_document:
            text += page.get_text()

        pdf_document.close()

        # Check if we extracted meaningful text
        text = text.strip()
        if len(text) < 50:
            return {
                "reply": "⚠️ I couldn't extract readable text from your PDF. This can happen with scanned documents or image-based PDFs. Please either:\n1. Upload a text-based PDF\n2. Paste your qualifications directly in the chat",
                "intent": "CAREER",
                "state": "AWAITING_CV",
                "error": "no_text_extracted"
            }

        # Route to career agent with the extracted text
        candidate_data = {"state": "AWAITING_CV"}
        response_data = await handle_career_query(text, session_id, candidate_data)

        # Store conversation with file path reference
        new_conv = Conversation(
            session_id=session_id,
            domain="CAREER",
            messages=[
                {"role": "user", "content": f"📄 Uploaded CV: {file.filename}"},
                {"role": "assistant", "content": response_data["reply"]}
            ],
            state_data={
                **response_data,
                "cv_file_path": str(file_path),
                "cv_original_filename": file.filename
            }
        )
        db.add(new_conv)
        db.commit()

        return response_data

    except Exception as e:
        print(f"Error processing PDF: {e}")
        import traceback
        traceback.print_exc()
        return {
            "reply": f"⚠️ Sorry, I had trouble processing your PDF: {str(e)}. Please try uploading a different file or paste your qualifications directly in the chat.",
            "intent": "CAREER",
            "state": "AWAITING_CV",
            "error": "processing_error"
        }

@app.post("/api/admin/login")
async def admin_login(req: AdminLoginRequest):
    """
    Authenticate admin with company credentials. Returns JWT for admin dashboard access.
    """
    if verify_admin_credentials(req.email, req.password):
        token = create_admin_token(req.email)
        return {"token": token, "email": req.email}
    raise HTTPException(status_code=401, detail="Invalid admin credentials")

@app.get("/api/chat/history/{session_id}")
async def get_chat_history(session_id: str, db: Session = Depends(get_db)):
    """
    Retrieves all messages for a given session.
    """
    conversations = db.query(Conversation).filter(Conversation.session_id == session_id).order_by(Conversation.created_at.asc()).all()
    
    history = []
    for conv in conversations:
        # conv.messages is stored as a list of message objects
        if isinstance(conv.messages, list):
            history.extend(conv.messages)
            
    return history

@app.get("/api/admin/tickets")
async def get_all_tickets(db: Session = Depends(get_db), _admin: dict = Depends(get_admin_user)):
    tickets = db.query(Ticket).order_by(Ticket.created_at.desc()).all()
    return [{"id": t.id, "session_id": t.session_id, "issue_summary": t.issue_summary, "error_details": t.error_details,
             "severity": t.severity, "priority": t.priority, "status": t.status, "resolution": t.resolution,
             "assigned_to": t.assigned_to, "created_at": t.created_at.isoformat() if t.created_at else None,
             "updated_at": t.updated_at.isoformat() if t.updated_at else None} for t in tickets]

@app.patch("/api/admin/tickets/{ticket_id}")
async def patch_ticket(ticket_id: int, req: TicketUpdateRequest, _admin: dict = Depends(get_admin_user)):
    """Update ticket status, resolution, or assigned_to."""
    ticket = await update_ticket(ticket_id, status=req.status, resolution=req.resolution, assigned_to=req.assigned_to)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return {"id": ticket.id, "status": ticket.status, "resolution": ticket.resolution, "assigned_to": ticket.assigned_to,
            "updated_at": ticket.updated_at.isoformat() if ticket.updated_at else None}

@app.get("/api/admin/candidates")
async def get_all_candidates(db: Session = Depends(get_db), _admin: dict = Depends(get_admin_user)):
    return db.query(Candidate).order_by(Candidate.created_at.desc()).all()

@app.get("/api/admin/sessions")
async def get_all_sessions(db: Session = Depends(get_db), _admin: dict = Depends(get_admin_user)):
    """
    Returns all sessions with aggregated data: conversations, candidates, tickets, CV paths.
    Use this for admin dashboard to track session IDs and data storage visually.
    """
    # Get all conversations grouped by session_id
    convs = db.query(Conversation).order_by(Conversation.created_at.desc()).all()
    candidates = db.query(Candidate).all()
    tickets = db.query(Ticket).all()

    # Build lookup by session_id
    candidates_by_session = {}
    for c in candidates:
        sid = c.session_id
        if sid not in candidates_by_session:
            candidates_by_session[sid] = []
        candidates_by_session[sid].append(c)

    tickets_by_session = {}
    for t in tickets:
        sid = t.session_id
        if sid not in tickets_by_session:
            tickets_by_session[sid] = []
        tickets_by_session[sid].append(t)

    # Aggregate conversations by session
    sessions_map = {}
    for conv in convs:
        sid = conv.session_id
        if sid not in sessions_map:
            sessions_map[sid] = {
                "session_id": sid,
                "conversations": [],
                "domains": set(),
                "last_activity": conv.created_at.isoformat() if conv.created_at else None,
                "message_count": 0,
                "cv_path": None,
                "cv_filename": None,
            }

        s = sessions_map[sid]
        s["conversations"].append({
            "id": conv.id,
            "domain": conv.domain,
            "message_count": len(conv.messages) if isinstance(conv.messages, list) else 0,
            "created_at": conv.created_at.isoformat() if conv.created_at else None,
        })
        s["domains"].add(conv.domain)

        # Track AI interest (SERVICES_AI = hot topic)
        if conv.domain == "SERVICES_AI":
            if "ai_queries" not in s:
                s["ai_queries"] = []
            if isinstance(conv.messages, list):
                for m in conv.messages:
                    if isinstance(m, dict) and m.get("role") == "user":
                        s["ai_queries"].append({
                            "query": (m.get("content") or "")[:150],
                            "created_at": conv.created_at.isoformat() if conv.created_at else None,
                        })
                        break
        s["message_count"] += len(conv.messages) if isinstance(conv.messages, list) else 0

        # Update last_activity if this conv is more recent
        if conv.created_at and (not s["last_activity"] or conv.created_at.isoformat() > s["last_activity"]):
            s["last_activity"] = conv.created_at.isoformat()

        # Extract CV path from career conversation state_data
        if conv.domain == "CAREER" and conv.state_data and isinstance(conv.state_data, dict):
            cv_path = conv.state_data.get("cv_file_path")
            cv_fn = conv.state_data.get("cv_original_filename")
            if cv_path:
                s["cv_path"] = cv_path
            if cv_fn:
                s["cv_filename"] = cv_fn

        # Extract employee info from EMPLOYEE conversation state_data
        if conv.domain == "EMPLOYEE" and conv.state_data and isinstance(conv.state_data, dict):
            emp_id = conv.state_data.get("employee_id")
            emp_name = conv.state_data.get("employee_name")
            emp_dept = conv.state_data.get("employee_department")
            emp_role = conv.state_data.get("employee_role")
            if emp_id or emp_name:
                s["employee_id"] = emp_id
                s["employee_name"] = emp_name
                s["employee_department"] = emp_dept
                s["employee_role"] = emp_role

    # Attach candidates, tickets, and ensure ai_queries is set
    for sid, s in sessions_map.items():
        s["domains"] = list(s["domains"])
        s["ai_queries"] = s.get("ai_queries", [])
        s["ai_interest_count"] = len(s["ai_queries"])
        s["candidates"] = [
            {"id": c.id, "role": c.classified_role, "score": c.score, "created_at": c.created_at.isoformat() if c.created_at else None}
            for c in candidates_by_session.get(sid, [])
        ]
        s["tickets"] = [
            {"id": t.id, "severity": t.severity, "summary": t.issue_summary[:80] + "..." if t.issue_summary and len(t.issue_summary) > 80 else (t.issue_summary or ""), "created_at": t.created_at.isoformat() if t.created_at else None}
            for t in tickets_by_session.get(sid, [])
        ]

    # Sort by last_activity descending
    result = sorted(sessions_map.values(), key=lambda x: x["last_activity"] or "", reverse=True)
    return result

@app.get("/api/admin/ai-interest")
async def get_ai_interest(db: Session = Depends(get_db), _admin: dict = Depends(get_admin_user)):
    """
    Returns all AI-related service queries (hot topics) for admin dashboard.
    Aggregates from SERVICES_AI conversations.
    """
    convs = db.query(Conversation).filter(Conversation.domain == "SERVICES_AI").order_by(Conversation.created_at.desc()).all()
    items = []
    for conv in convs:
        user_msg = None
        if isinstance(conv.messages, list):
            for m in conv.messages:
                if isinstance(m, dict) and m.get("role") == "user":
                    user_msg = (m.get("content") or "")[:200]
                    break
        items.append({
            "session_id": conv.session_id,
            "query": user_msg or "(no message)",
            "created_at": conv.created_at.isoformat() if conv.created_at else None,
        })
    return items

@app.get("/api/tickets/{ticket_id}")
async def get_ticket(ticket_id: int):
    ticket = await get_ticket_by_id(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
