from backend.database import SessionLocal, Ticket
from sqlalchemy.orm import Session
from datetime import datetime

async def create_ticket(session_id: str, summary: str, severity: str, error_details: dict = None):
    """
    Creates a support ticket in the database.
    error_details: optional dict with product, error_code, issue_type for structured problem info.
    """
    db = SessionLocal()
    try:
        new_ticket = Ticket(
            session_id=session_id,
            issue_summary=summary,
            severity=severity,
            status="Open",
            error_details=error_details
        )
        db.add(new_ticket)
        db.commit()
        db.refresh(new_ticket)
        return new_ticket
    finally:
        db.close()

async def update_ticket(ticket_id: int, status: str = None, resolution: str = None, assigned_to: str = None):
    """
    Updates ticket status, resolution, or assigned_to.
    """
    db = SessionLocal()
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return None
        if status is not None:
            ticket.status = status
        if resolution is not None:
            ticket.resolution = resolution
        if assigned_to is not None:
            ticket.assigned_to = assigned_to
        ticket.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(ticket)
        return ticket
    finally:
        db.close()

async def get_ticket_by_id(ticket_id: int):
    """
    Retrieves a ticket by its ID.
    """
    db = SessionLocal()
    try:
        return db.query(Ticket).filter(Ticket.id == ticket_id).first()
    finally:
        db.close()
