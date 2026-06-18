"""
FastAPI Backend
===============

The API server that sits between the React frontend and your RAG agent.
Handles one core endpoint: POST /api/ask — takes a question and user 
profile, returns a grounded answer with citations.

WHY THIS FILE EXISTS:
The React frontend runs in a browser. Browsers can't call Python 
functions directly — they communicate via HTTP. This server translates 
HTTP requests into RAG agent calls and sends the results back as JSON.

USAGE:
    uvicorn src.api:app --reload --port 8000

    Then visit http://localhost:8000/docs for interactive API docs.
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from src.agents.rag_agent import RAGAgent


# Initialize the app
app = FastAPI(
    title="F1 Visa Assistant API",
    description="AI-powered immigration guidance for F-1 students",
    version="0.1.0",
)

# CORS middleware — this is critical
# Without this, your React frontend (running on localhost:3000)
# cannot talk to your FastAPI backend (running on localhost:8000).
# Browsers block requests between different ports by default
# for security reasons. CORS tells the browser "it's ok, allow
# requests from these origins."
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",    # React dev server
        "http://localhost:5173",    # Vite dev server
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "https://aweh-seven.vercel.app",   # Vercel production
    ],
    allow_origin_regex=r"https://aweh-.*-vulalearn\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the RAG agent once when the server starts.
# This avoids creating a new database connection and API client
# for every single request, which would be slow and wasteful.
agent = RAGAgent()


# ============================================================
# Request and Response Models
# ============================================================
# Pydantic models define the exact shape of data the API accepts
# and returns. If someone sends a request missing required fields,
# FastAPI automatically returns a clear error message.
# This is called "validation" and it prevents your server from
# crashing on malformed requests.

class UserProfile(BaseModel):
    """The student's profile collected during onboarding."""
    university: Optional[str] = None
    degree_level: Optional[str] = None
    program: Optional[str] = None
    f1_start_date: Optional[str] = None
    i20_end_date: Optional[str] = None
    opt_used: Optional[bool] = None
    cpt_months_used: Optional[int] = None
    currently_employed: Optional[bool] = None
    has_startup: Optional[bool] = None
    primary_concern: Optional[str] = None


class AskRequest(BaseModel):
    """The incoming question from the frontend."""
    question: str
    profile: Optional[UserProfile] = None
    conversation_id: Optional[str] = None


class SourceInfo(BaseModel):
    """A single source document used in the answer."""
    source_name: str
    source_url: Optional[str] = None
    page_number: Optional[int] = None
    relevance_score: float


class AskResponse(BaseModel):
    """The response sent back to the frontend."""
    answer: str
    sources: list[SourceInfo]
    num_sources: int


# ============================================================
# API Endpoints
# ============================================================

@app.get("/")
def root():
    """Health check — confirms the server is running."""
    return {
        "status": "ok",
        "service": "F1 Visa Assistant API",
        "version": "0.1.0",
    }


@app.post("/api/ask", response_model=AskResponse)
def ask_question(request: AskRequest):
    """
    Main endpoint. Takes a question (and optional profile),
    returns a grounded answer with citations.
    
    The frontend calls this every time the user sends a message.
    """
    # If a profile was provided, build a context string
    # that gets prepended to the question
    question = request.question

    if request.profile and request.profile.university:
        profile_context = build_profile_context(request.profile)
        question = f"{profile_context}\n\nQuestion: {request.question}"

    # Call the RAG agent
    result = agent.answer(question)

    # Format sources for the frontend
    sources = []
    for chunk in result["chunks_used"]:
        sources.append(SourceInfo(
            source_name=chunk["source_name"],
            source_url=chunk.get("source_url"),
            page_number=chunk.get("page_number"),
            relevance_score=chunk["relevance_score"],
        ))

    return AskResponse(
        answer=result["answer"],
        sources=sources,
        num_sources=result["num_chunks"],
    )


def build_profile_context(profile: UserProfile) -> str:
    """
    Converts a user profile into a natural language context string
    that gets prepended to the question.
    
    This is the profile-aware query rewriting we discussed earlier.
    Instead of building a separate agent for this, we do it as a
    simple string format for v1. The effect is the same — Claude
    sees the student's situation and tailors the answer.
    """
    parts = ["Here is the student's situation:"]

    if profile.university:
        parts.append(f"- University: {profile.university}")
    if profile.degree_level:
        parts.append(f"- Degree level: {profile.degree_level}")
    if profile.program:
        parts.append(f"- Program: {profile.program}")
    if profile.f1_start_date:
        parts.append(f"- F-1 status start date: {profile.f1_start_date}")
    if profile.i20_end_date:
        parts.append(f"- I-20 end date: {profile.i20_end_date}")
    if profile.opt_used is not None:
        parts.append(f"- Has used OPT: {'Yes' if profile.opt_used else 'No'}")
    if profile.cpt_months_used is not None:
        parts.append(f"- CPT months used: {profile.cpt_months_used}")
    if profile.currently_employed is not None:
        parts.append(f"- Currently employed: {'Yes' if profile.currently_employed else 'No'}")
    if profile.has_startup is not None:
        parts.append(f"- Has a startup: {'Yes' if profile.has_startup else 'No'}")
    if profile.primary_concern:
        parts.append(f"- Primary concern: {profile.primary_concern}")

    return "\n".join(parts)


# ============================================================
# Run with: uvicorn src.api:app --reload --port 8000
# Then visit: http://localhost:8000/docs
# ============================================================