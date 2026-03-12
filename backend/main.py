import os
from fastapi import FastAPI, Depends, HTTPException, Body, Header, UploadFile, File, Form
import fitz  # PyMuPDF
import io
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel

from backend.database import get_db, init_db, Conversation
from backend.auth import verify_token, create_access_token
from backend.agents.intent_classifier import classify_intent
from backend.agents.services_agent import handle_services_query
from backend.agents.career_agent import handle_career_query
from backend.agents.customer_agent import handle_customer_query
from backend.agents.employee_agent import handle_employee_query
from backend.utils.ticket_manager import get_ticket_by_id

app = FastAPI(title="Rannlab Technologies Enterprise Chatbot")

@app.post("/api/mock-token")
async def get_mock_token(details: dict = Body(None)):
    """
    Returns a mock JWT for testing employee flow.
    """
    mock_payload = {
        "employee_id": "EMP123",
        "name": details.get("email", "Test Employee").split("@")[0] if details else "Test Employee",
        "department": details.get("department", "HR") if details else "HR",
        "role": "Manager",
        "onboarding_mode": True
    }
    token = create_access_token(mock_payload)
    return {"token": token}

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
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
    
    # 1. Intent Classification
    # If a domain is explicitly passed from the frontend (Role Selection), use it.
    if request.domain:
        intent = request.domain.upper()
    # If we have candidate_data, we are likely in a Career flow.
    elif request.candidate_data and request.candidate_data.get("state"):
        intent = "CAREER"
    else:
        intent_data = await classify_intent(message)
        intent = intent_data.get("intent", "SERVICES")
    
    response_data = {"reply": "", "intent": intent}
    
    # 2. Route to correct agent
    if intent == "EMPLOYEE":
        if not user_token:
            # Fallback to services if no token, but explain why
            response_data = await handle_services_query(message, False)
            response_data["reply"] = "It looks like you're asking an internal employee question. I need you to be logged in to answer that. For now, here's what I can tell you from our public services:\n\n" + response_data["reply"]
        else:
            try:
                employee_info = verify_token(user_token)
                response_data = await handle_employee_query(message, employee_info)
            except Exception as e:
                print(f"Auth error: {e}")
                raise HTTPException(status_code=401, detail="Invalid employee token")
        
    elif intent == "CAREER":
        response_data = await handle_career_query(message, session_id, request.candidate_data)
        
    elif intent == "CUSTOMER_ISSUE":
        response_data = await handle_customer_query(message, session_id)
        
    elif intent == "SERVICES_AI" or intent == "SERVICES":
        is_ai_priority = intent == "SERVICES_AI"
        response_data = await handle_services_query(message, is_ai_priority)
        
    else:
        # Default fallback to services
        response_data = await handle_services_query(message, False)

    # 3. Store conversation
    new_conv = Conversation(
        session_id=session_id,
        domain=intent,
        messages=[{"role": "user", "content": message}, {"role": "assistant", "content": response_data["reply"]}],
        state_data=response_data # Store the full response as the new state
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
    Endpoint to handle PDF uploads and parse them using PyMuPDF.
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    try:
        # Read PDF content
        content = await file.read()
        pdf_document = fitz.open(stream=io.BytesIO(content), filetype="pdf")
        
        text = ""
        for page in pdf_document:
            text += page.get_text()
            
        pdf_document.close()
        
        if not text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from PDF")
            
        # Route to career agent with the extracted text
        # We simulate candidate_data as if we are in the flow
        candidate_data = {"state": "AWAITING_CV"}
        response_data = await handle_career_query(text, session_id, candidate_data)
        
        # Store conversation
        new_conv = Conversation(
            session_id=session_id,
            domain="CAREER",
            messages=[
                {"role": "user", "content": f"Uploaded CV: {file.filename}"}, 
                {"role": "assistant", "content": response_data["reply"]}
            ]
        )
        db.add(new_conv)
        db.commit()
        
        return response_data
        
    except Exception as e:
        print(f"Error processing PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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
async def get_all_tickets(db: Session = Depends(get_db)):
    return db.query(Ticket).order_by(Ticket.created_at.desc()).all()

@app.get("/api/admin/candidates")
async def get_all_candidates(db: Session = Depends(get_db)):
    return db.query(Candidate).order_by(Candidate.created_at.desc()).all()

@app.get("/api/tickets/{ticket_id}")
async def get_ticket(ticket_id: int):
    ticket = await get_ticket_by_id(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
