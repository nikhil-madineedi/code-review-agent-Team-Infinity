from typing import Literal, Optional
from pydantic import BaseModel, Field


SupportedLanguage = Literal["Python", "Java", "JavaScript", "C", "C++"]
SeverityLevel = Literal["Critical", "High", "Medium", "Low"]
FeedbackAction = Literal["Accept", "Reject", "Not relevant", "Already handled"]


class ReviewIssue(BaseModel):
    title: str = Field(..., min_length=1)
    severity: SeverityLevel
    category: str = Field(default="Code Quality")
    explanation: str = Field(..., min_length=1)
    snippet_or_line: str = Field(default="")
    suggested_improvement: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)


class AIReviewPayload(BaseModel):
    summary: str = Field(..., min_length=1)
    no_significant_issues: bool = False
    issues: list[ReviewIssue] = Field(default_factory=list)


class RetrievedMemoryItem(BaseModel):
    id: str = ""
    text: str
    memory_type: str = "experience"
    context: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    reason_useful: str = ""
    score: Optional[float] = None
    created_at: Optional[str] = None


class ReviewCreateRequest(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=100)
    language: SupportedLanguage
    code: str = Field(..., min_length=1, max_length=50000)


class FeedbackRecord(BaseModel):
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
    id: int
    project_name: str
    bank_id: str
    language: str
    issue_count: int
    status: str
    memory_status: str
    created_at: str


class FeedbackCreateRequest(BaseModel):
    issue_index: int = Field(..., ge=0)
    action: FeedbackAction
    explanation: str = Field(default="", max_length=2000)


class FeedbackCreateResponse(BaseModel):
    feedback: FeedbackRecord
    bank_id: str
    memory_saved: bool
    memory_error: Optional[str] = None
    repeated_pattern_retained: bool = False


class StandardCreateRequest(BaseModel):
    project_name: str = Field(default="default", min_length=1, max_length=100)
    category: str = Field(default="General", min_length=1, max_length=60)
    rule_text: str = Field(..., min_length=3, max_length=1000)


class StandardUpdateRequest(BaseModel):
    category: str = Field(default="General", min_length=1, max_length=60)
    rule_text: str = Field(..., min_length=3, max_length=1000)


class StandardRecord(BaseModel):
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
    project_name: str
    bank_id: str
    standards: list[StandardRecord]
    hindsight_memories: list[RetrievedMemoryItem]
    memory_available: bool
    memory_error: Optional[str] = None


class MemorySearchRequest(BaseModel):
    project_name: str = Field(default="default", min_length=1, max_length=100)
    query: str = Field(..., min_length=1, max_length=500)


class MemoryExplorerResponse(BaseModel):
    project_name: str
    bank_id: str
    available: bool
    error: Optional[str] = None
    total: int = 0
    memories: list[RetrievedMemoryItem] = Field(default_factory=list)
    reflection_summary: Optional[str] = None


class DashboardStatsResponse(BaseModel):
    total_reviews: int
    total_issues: int
    saved_memories_count: Optional[int] = None
    memory_available: bool
    memory_error: Optional[str] = None
    active_bank_id: str
    recent_reviews: list[ReviewHistoryItem]


class HealthResponse(BaseModel):
    status: str
    database: str
    groq_configured: bool
    groq_model: str
    hindsight_configured: bool
    hindsight_connected: bool
    hindsight_version: Optional[str] = None
    hindsight_error: Optional[str] = None
