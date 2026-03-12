from backend.database import SessionLocal, Ticket
from sqlalchemy.orm import Session

async def create_ticket(session_id: str, summary: str, severity: str):
    """
    Creates a support ticket in the database.
    """
    db = SessionLocal()
    try:
        new_ticket = Ticket(
            session_id=session_id,
            issue_summary=summary,
            severity=severity,
            status="Open"
        )
        db.add(new_ticket)
        db.commit()
        db.refresh(new_ticket)
        return new_ticket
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
