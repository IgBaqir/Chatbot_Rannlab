from sqlalchemy import create_engine, Column, Integer, String, JSON, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime
from .config import settings

engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    domain = Column(String)
    messages = Column(JSON)  # List of message objects
    state_data = Column(JSON, nullable=True) # For storing agent state
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    issue_summary = Column(Text)
    severity = Column(String)  # P0, P1, P2
    status = Column(String, default="Open")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    profile_json = Column(JSON)
    interview_qa = Column(JSON)
    score = Column(Integer)
    classified_role = Column(String)
    classified_dept = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
