"""Pydantic request, response, and AI output validation schemas for CodeMind AI."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


SupportedLanguage = Literal["Python", "Java", "JavaScript", "C", "C++"]
SeverityLevel = Literal["Critical", "High", "Medium", "Low"]
FeedbackAction = Literal["Accept", "Reject", "Not relevant", "Already handled"]


# ---------------------------------------------------------------------------
# AI Review Output Schemas (used to validate JSON returned by Groq)
# ---------------------------------------------------------------------------

class ReviewIssue(BaseModel):
    """A single finding identified during an AI code review."""

    title: str = Field(..., min_length=1)
    severity: SeverityLevel
    category: str = Field(default="Code Quality")
    explanation: str = Field(..., min_length=1)
    snippet_or_line: str = Field(default="")
    suggested_improvement: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)


class AIReviewPayload(BaseModel):
    """Top-level structured JSON payload expected from Groq."""

    summary: str = Field(..., min_length=1)
    no_significant_issues: bool = False
    issues: list[ReviewIssue] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Hindsight Memory Schemas
# ---------------------------------------------------------------------------

class RetrievedMemoryItem(BaseModel):
    """Normalized memory unit displayed in the UI and passed to Groq."""

    id: str = ""
    text: str
    memory_type: str = "experience"
    context: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    reason_useful: str = ""
    score: Optional[float] = None
    created_at: Optional[str] = None


class MemorySearchRequest(BaseModel):
    """Request body for semantic recall inside Memory Explorer."""

    project_name: str = Field(default="default", min_length=1, max_length=100)
    query: str = Field(..., min_length=1, max_length=500)


class MemoryExplorerResponse(BaseModel):
    """Response returned by memory listing and semantic search endpoints."""

    project_name: str
    bank_id: str
    available: bool
    error: Optional[str] = None
    total: int = 0
    memories: list[RetrievedMemoryItem] = Field(default_factory=list)
    reflection_summary: Optional[str] = None


# ---------------------------------------------------------------------------
# Code Review & History Schemas
# ---------------------------------------------------------------------------

class ReviewCreateRequest(BaseModel):
    """Input payload when a developer submits code for review."""

    project_name: str = Field(..., min_length=1, max_length=100)
    language: SupportedLanguage
    code: str = Field(..., min_length=1, max_length=50000)


class FeedbackRecord(BaseModel):
    """Saved developer feedback linked to a specific issue in a review."""

    id: int
    review_id: int
    issue_index: int
    issue_title: str
    action: FeedbackAction
    explanation: str = ""
    memory_saved: bool
    memory_error: Optional[str] = None
    created_at: str


class ReviewDetailResponse(BaseModel):
    """Full review details including code, AI issues, memories, and feedbacks."""

    id: int
    project_name: str
    bank_id: str
    language: str
    code: str
    summary: str
    no_significant_issues: bool
    issues: list[ReviewIssue]
    retrieved_memories: list[RetrievedMemoryItem]
    reflection_summary: Optional[str] = None
    memory_status: str
    memory_warning: Optional[str] = None
    status: str
    created_at: str
    feedbacks: list[FeedbackRecord] = Field(default_factory=list)


class ReviewHistoryItem(BaseModel):
    """Lightweight summary row shown on the Dashboard and Review History table."""

    id: int
    project_name: str
    bank_id: str
    language: str
    issue_count: int
    status: str
    memory_status: str
    created_at: str


# ---------------------------------------------------------------------------
# Developer Feedback Schemas
# ---------------------------------------------------------------------------

class FeedbackCreateRequest(BaseModel):
    """Request body when a developer reacts to an AI review finding."""

    issue_index: int = Field(..., ge=0)
    action: FeedbackAction
    explanation: str = Field(default="", max_length=2000)


class FeedbackCreateResponse(BaseModel):
    """Result of saving developer feedback to Hindsight and SQLite."""

    feedback: FeedbackRecord
    bank_id: str
    memory_saved: bool
    memory_error: Optional[str] = None
    repeated_pattern_retained: bool = False


# ---------------------------------------------------------------------------
# Team Coding Standards Schemas
# ---------------------------------------------------------------------------

class StandardCreateRequest(BaseModel):
    """Request body to add a new team coding standard."""

    project_name: str = Field(default="default", min_length=1, max_length=100)
    category: str = Field(default="General", min_length=1, max_length=60)
    rule_text: str = Field(..., min_length=3, max_length=1000)


class StandardUpdateRequest(BaseModel):
    """Request body to edit an existing team coding standard."""

    category: str = Field(default="General", min_length=1, max_length=60)
    rule_text: str = Field(..., min_length=3, max_length=1000)


class StandardRecord(BaseModel):
    """Stored team coding standard with its Hindsight save status."""

    id: int
    project_name: str
    bank_id: str
    category: str
    rule_text: str
    memory_saved: bool
    memory_error: Optional[str] = None
    created_at: str
    updated_at: str


class StandardsListResponse(BaseModel):
    """Combined list of local standard records and live Hindsight standard memories."""

    project_name: str
    bank_id: str
    standards: list[StandardRecord]
    hindsight_memories: list[RetrievedMemoryItem]
    memory_available: bool
    memory_error: Optional[str] = None


# ---------------------------------------------------------------------------
# Dashboard & Health Schemas
# ---------------------------------------------------------------------------

class DashboardStatsResponse(BaseModel):
    """Overview metrics displayed on the Dashboard page."""

    total_reviews: int
    total_issues: int
    saved_memories_count: Optional[int] = None
    memory_available: bool
    memory_error: Optional[str] = None
    active_bank_id: str
    recent_reviews: list[ReviewHistoryItem]


class HealthResponse(BaseModel):
    """Service status payload checked by the frontend sidebar indicator."""

    status: str
    database: str
    groq_configured: bool
    groq_model: str
    hindsight_configured: bool
    hindsight_connected: bool
    hindsight_version: Optional[str] = None
    hindsight_error: Optional[str] = None
