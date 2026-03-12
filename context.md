# Rannlab Technologies Enterprise AI Chatbot - Project Context

## Project Overview
Rannlab Technologies Enterprise Chatbot is a multi-domain AI assistant designed to handle four key business areas: Public Services, Recruitment (Career), Customer Support, and Internal Employee Portal. It utilizes Retrieval-Augmented Generation (RAG) to provide accurate, data-driven responses based on the company's private knowledge base.

---

## Core Features & Functionality

### 1. Multi-Domain Routing
The system supports four distinct domains, each managed by a specialized AI agent:
- **Services**: Answers questions about Rannlab's AI products, pricing, and solutions. Includes automated CTA for booking demos.
- **Career**: Handles the end-to-end recruitment flow. Features PDF resume parsing, job matching, and a structured 5-question AI interview.
- **Customer Support**: Identifies technical issues, creates support tickets in the database, and escalates critical problems via Slack webhooks.
- **Employee Portal**: Provides internal team members with access to department-specific (HR, BD, Engineering) policies and goals using JWT-based authentication.

### 2. Technical Stack
- **Backend**: FastAPI (Python), SQLAlchemy (ORM), Uvicorn (Server).
- **AI/LLM**: OpenAI GPT-4o (Reasoning) and GPT-4o-mini (Utility/Intent Classification).
- **Vector Database**: FAISS (Local vector stores for RAG).
- **Database**: SQLite (`test.db`) for storing conversations, tickets, and candidate profiles.
- **Frontend**: React (Vite), Tailwind CSS, Framer Motion (Animations), Axios (API calls).
- **Parsing**: PyMuPDF (fitz) for extracting text from PDF resumes.

### 3. Key Implementations & Fixes
- **Backend State Management**: Implemented a persistent state system in the database (`state_data` column in `conversations`) to maintain context across multi-turn flows (e.g., job applications).
- **PDF Processing**: True file-level parsing for resumes, allowing the AI to "read" uploaded documents.
- **Role Selection Landing Screen**: A modern UI entry point that allows users to pre-configure their chat context.
- **Admin Dashboard**: A built-in frontend viewer to browse Support Tickets and Candidate applications directly from the database.
- **CORS & Session Persistence**: Fixed cross-origin issues and implemented `localStorage` session tracking to preserve chat history.

---

## Project Structure

### Backend (`/backend`)
- `main.py`: Entry point, API endpoints, and core routing logic.
- `database.py`: Database models (Ticket, Candidate, Conversation) and connection logic.
- `ingest.py`: Script to process `chatbot_data/` into FAISS vector stores.
- `auth.py`: JWT token generation and verification.
- `agents/`: Domain-specific logic (Services, Career, Customer, Employee).
- `rag/`: RAG retriever and FAISS store management.
- `utils/`: Ticket numbering and Slack escalation logic.

### Frontend (`/frontend`)
- `src/App.jsx`: Main state controller (Role Selection vs. Chat).
- `src/api.js`: Centralized API service layer.
- `src/components/`:
    - `RoleSelection.jsx`: Landing screen cards.
    - `ChatWindow.jsx`: Primary chat interface with auto-scroll and history loading.
    - `AdminDashboard.jsx`: Database viewer for tickets and candidates.
    - `FileUpload.jsx`: Integrated PDF upload component.

### Data (`/chatbot_data`)
- Categorized text files for all domains (Services, Support, Career, Employee).
- Rebranded from "NexaTech" to "Rannlab Technologies".

---

## Environment Configuration
- **Backend Port**: 8001 (configured to avoid conflicts).
- **Frontend Port**: 5173 (standard Vite port).
- **Database**: `backend/test.db` (Auto-generated on startup).
- **Vector Stores**: `backend/vector_stores/`.

---

## How to Run
1. **Ingest Data**: `python3 backend/ingest.py`
2. **Start Backend**: `python3 backend/main.py`
3. **Start Frontend**: `npm run dev` (from `/frontend`)
