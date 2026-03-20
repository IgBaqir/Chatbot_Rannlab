from sqlalchemy import create_engine, Column, Integer, String, JSON, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import datetime
from .config import settings

engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=True)  # Nullable for anonymous sessions
    role = Column(String)  # employee, customer, candidate
    department = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Optional link to user
    domain = Column(String)
    messages = Column(JSON)  # List of message objects
    state_data = Column(JSON, nullable=True) # For storing agent state
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Link to user if available
    issue_summary = Column(Text)  # Main problem description
    error_details = Column(JSON, nullable=True)  # Structured: product, error_code, issue_type
    severity = Column(String)  # P0, P1, P2
    priority = Column(String, default="Medium")  # Critical, High, Medium, Low
    status = Column(String, default="Open")  # Open, In Progress, Resolved, Closed
    resolution = Column(Text, nullable=True)  # Resolution notes when closed
    assigned_to = Column(String, nullable=True)  # Engineer/team assigned
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Link to user if available
    profile_json = Column(JSON)
    interview_qa = Column(JSON)
    score = Column(Integer)
    classified_role = Column(String)
    classified_dept = Column(String)
    classified_seniority = Column(String, nullable=True)  # Junior, Mid, Senior
    cv_url = Column(String, nullable=True)  # Path or URL to CV file
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Escalation(Base):
    __tablename__ = "escalations"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=True)
    reason = Column(String)  # Why this was escalated
    assigned_engineer = Column(String)  # Who is handling this
    category = Column(String)  # SERVICES_ESCALATION, HR_RECRUITMENT, etc.
    urgency = Column(String)  # low, medium, high
    status = Column(String, default="Open")  # Open, In Progress, Resolved
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)
    _migrate_tickets()

def _migrate_tickets():
    """Add new columns to tickets table if they don't exist (SQLite)."""
    if "sqlite" not in settings.DATABASE_URL:
        return
    from sqlalchemy import text
    with engine.connect() as conn:
        for col, col_type in [("error_details", "TEXT"), ("resolution", "TEXT"), ("updated_at", "DATETIME")]:
            try:
                conn.execute(text(f"ALTER TABLE tickets ADD COLUMN {col} {col_type}"))
                conn.commit()
            except Exception:
                pass  # Column already exists

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
