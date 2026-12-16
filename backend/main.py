"""FastAPI entry point and HTTP routes for CodeMind AI."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import database
from feedback import process_developer_feedback
from hindsight_memory import HindsightMemoryService, build_bank_id
from reviewer import GroqServiceError, analyze_code_with_groq, get_groq_model, is_groq_configured
from schemas import (
    DashboardStatsResponse,
    FeedbackCreateRequest,
    FeedbackCreateResponse,
    HealthResponse,
    MemoryExplorerResponse,
    MemorySearchRequest,
    ReviewCreateRequest,
    ReviewDetailResponse,
    ReviewHistoryItem,
    StandardCreateRequest,
    StandardRecord,
    StandardsListResponse,
    StandardUpdateRequest,
)


# Load environment variables from backend/.env if the file exists.
load_dotenv(Path(__file__).resolve().parent / ".env")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite tables automatically when the FastAPI server starts."""
    database.init_db()
    yield


app = FastAPI(
    title="CodeMind AI API",
    description="AI Code Review Agent That Learns Team Coding Standards via Hindsight Memory",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow local Vite development servers to call this API directly if needed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

memory_service = HindsightMemoryService()


# ---------------------------------------------------------------------------
# Health & Dashboard Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check SQLite, Groq API key presence, and live Hindsight connectivity."""
    db_status = "ok"
    try:
        conn = database.get_connection()
        conn.execute("SELECT 1")
        conn.close()
    except Exception as exc:
        db_status = f"error: {exc}"

    hs_status = await memory_service.check_connection()
    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        database=db_status,
        groq_configured=is_groq_configured(),
        groq_model=get_groq_model(),
        hindsight_configured=hs_status["configured"],
        hindsight_connected=hs_status["connected"],
        hindsight_version=hs_status["version"],
        hindsight_error=hs_status["error"],
    )


@app.get("/api/dashboard", response_model=DashboardStatsResponse)
async def get_dashboard(project_name: Optional[str] = Query(default=None)) -> DashboardStatsResponse:
    """Return review counts, recent reviews, and live Hindsight memory totals."""
    metrics = database.get_dashboard_metrics()
    recent_rows = database.list_reviews(project_name=project_name, limit=8)
    recent_reviews = [ReviewHistoryItem(**item) for item in recent_rows]

    bank_ids = database.list_distinct_bank_ids()
    active_bank = build_bank_id(project_name or "default")
    if active_bank not in bank_ids:
        bank_ids.append(active_bank)

    memory_count_res = await memory_service.count_memories_across_banks(bank_ids)
    return DashboardStatsResponse(
        total_reviews=metrics["total_reviews"],
        total_issues=metrics["total_issues"],
        saved_memories_count=memory_count_res["count"],
        memory_available=memory_count_res["available"],
        memory_error=memory_count_res["error"],
        active_bank_id=active_bank,
        recent_reviews=recent_reviews,
    )


# ---------------------------------------------------------------------------
# Code Review, History & Developer Feedback Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/reviews", response_model=ReviewDetailResponse)
async def submit_code_review(payload: ReviewCreateRequest) -> ReviewDetailResponse:
    """Run a personalized code review: Recall/Reflect from Hindsight -> Groq -> SQLite."""
    project_name = payload.project_name.strip()
    if not project_name:
        raise HTTPException(status_code=400, detail="Project or team name is required.")
    if not payload.code.strip():
        raise HTTPException(status_code=400, detail="Code content cannot be empty.")

    # Step 1: Retrieve relevant team memories and reflection from Hindsight.
    memory_context = await memory_service.recall_and_reflect_for_review(
        project_name=project_name,
        language=payload.language,
        code=payload.code,
    )

    retrieved_memories = memory_context["memories"]
    reflection_summary = memory_context["reflection"]
    bank_id = memory_context["bank_id"]

    # If Hindsight is unreachable, continue in degraded mode and warn the frontend.
    memory_status = "connected" if memory_context["available"] else "degraded"
    memory_warning = None if memory_context["available"] else memory_context["error"]

    # Step 2: Send code and retrieved memories to Groq for structured analysis.
    try:
        ai_result = await analyze_code_with_groq(
            project_name=project_name,
            language=payload.language,
            code=payload.code,
            retrieved_memories=retrieved_memories,
            reflection_summary=reflection_summary,
        )
    except GroqServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unexpected error while processing code review.",
        ) from exc

    # Step 3: Save review results in SQLite so they appear in Review History.
    issues_dicts = [issue.model_dump() for issue in ai_result.issues]
    review_id = database.create_review(
        project_name=project_name,
        bank_id=bank_id,
        language=payload.language,
        code=payload.code,
        summary=ai_result.summary,
        no_significant_issues=ai_result.no_significant_issues,
        issues=issues_dicts,
        retrieved_memories=retrieved_memories,
        reflection_summary=reflection_summary,
        memory_status=memory_status,
        memory_warning=memory_warning,
    )

    saved_review = database.get_review_by_id(review_id)
    if saved_review is None:
        raise HTTPException(status_code=500, detail="Failed to load saved review.")
    return ReviewDetailResponse(**saved_review)


@app.get("/api/reviews", response_model=list[ReviewHistoryItem])
async def get_review_history(
    project_name: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[ReviewHistoryItem]:
    """List past reviews stored in SQLite."""
    rows = database.list_reviews(project_name=project_name, limit=limit)
    return [ReviewHistoryItem(**row) for row in rows]


@app.get("/api/reviews/{review_id}", response_model=ReviewDetailResponse)
async def get_single_review(review_id: int) -> ReviewDetailResponse:
    """Fetch full details for a single past review."""
    review = database.get_review_by_id(review_id)
    if review is None:
        raise HTTPException(status_code=404, detail=f"Review {review_id} not found.")
    return ReviewDetailResponse(**review)


@app.post("/api/reviews/{review_id}/feedback", response_model=FeedbackCreateResponse)
async def submit_feedback(review_id: int, payload: FeedbackCreateRequest) -> FeedbackCreateResponse:
    """Save developer feedback for an issue and retain it in Hindsight."""
    try:
        result = await process_developer_feedback(
            review_id=review_id,
            issue_index=payload.issue_index,
            action=payload.action,
            explanation=payload.explanation,
            memory_service=memory_service,
        )
        return FeedbackCreateResponse(**result)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Team Coding Standards Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/standards", response_model=StandardsListResponse)
async def get_team_standards(project_name: str = Query(default="default")) -> StandardsListResponse:
    """Return local standard records and Hindsight memories tagged as coding standards."""
    clean_project = project_name.strip() or "default"
    bank_id = build_bank_id(clean_project)
    local_standards = [
        StandardRecord(**item) for item in database.list_standards(project_name=clean_project)
    ]
    hindsight_res = await memory_service.list_memories(
        project_name=clean_project,
        tags=["coding-standard"],
        limit=100,
    )
    return StandardsListResponse(
        project_name=clean_project,
        bank_id=bank_id,
        standards=local_standards,
        hindsight_memories=hindsight_res["memories"],
        memory_available=hindsight_res["available"],
        memory_error=hindsight_res["error"],
    )


@app.post("/api/standards", response_model=StandardRecord)
async def add_team_standard(payload: StandardCreateRequest) -> StandardRecord:
    """Retain a new team coding standard in Hindsight and record it in SQLite."""
    clean_project = payload.project_name.strip() or "default"
    clean_category = payload.category.strip() or "General"
    clean_rule = payload.rule_text.strip()
    cat_tag = clean_category.lower().replace(" ", "-")

    content = (
        f"Team coding standard for project '{clean_project}' (category: {clean_category}): "
        f"{clean_rule}. Always check for adherence to this standard during code reviews."
    )
    retain_res = await memory_service.retain_memory(
        project_name=clean_project,
        content=content,
        context="team-coding-standard",
        tags=["coding-standard", cat_tag],
        metadata={"project": clean_project, "category": clean_category},
    )
    record = database.create_standard(
        project_name=clean_project,
        bank_id=retain_res["bank_id"],
        category=clean_category,
        rule_text=clean_rule,
        memory_saved=bool(retain_res["saved"]),
        memory_error=retain_res["error"],
    )
    return StandardRecord(**record)


@app.put("/api/standards/{standard_id}", response_model=StandardRecord)
async def update_team_standard(
    standard_id: int,
    payload: StandardUpdateRequest,
) -> StandardRecord:
    """Update an existing team coding standard and retain the revised rule in Hindsight."""
    existing_list = database.list_standards()
    target = next((s for s in existing_list if s["id"] == standard_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail=f"Standard {standard_id} not found.")

    clean_project = target["project_name"]
    clean_category = payload.category.strip() or "General"
    clean_rule = payload.rule_text.strip()
    cat_tag = clean_category.lower().replace(" ", "-")

    content = (
        f"Updated team coding standard for project '{clean_project}' (category: {clean_category}): "
        f"{clean_rule}. Use this updated rule instead of older conflicting wording."
    )
    retain_res = await memory_service.retain_memory(
        project_name=clean_project,
        content=content,
        context="team-coding-standard-updated",
        tags=["coding-standard", cat_tag],
        metadata={"project": clean_project, "category": clean_category, "standard_id": str(standard_id)},
    )
    updated = database.update_standard(
        standard_id=standard_id,
        category=clean_category,
        rule_text=clean_rule,
        memory_saved=bool(retain_res["saved"]),
        memory_error=retain_res["error"],
    )
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Standard {standard_id} not found.")
    return StandardRecord(**updated)


# ---------------------------------------------------------------------------
# Memory Explorer Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/memories", response_model=MemoryExplorerResponse)
async def get_memories(
    project_name: str = Query(default="default"),
    search_query: Optional[str] = Query(default=None),
    memory_type: Optional[str] = Query(default=None),
    include_reflection: bool = Query(default=True),
    limit: int = Query(default=100, ge=1, le=200),
) -> MemoryExplorerResponse:
    """List memories stored in Hindsight for a project, optionally with a reflection summary."""
    clean_project = project_name.strip() or "default"
    result = await memory_service.list_memories(
        project_name=clean_project,
        search_query=search_query,
        memory_type=memory_type,
        include_reflection=include_reflection,
        limit=limit,
    )
    return MemoryExplorerResponse(
        project_name=clean_project,
        bank_id=result["bank_id"],
        available=result["available"],
        error=result["error"],
        total=result["total"],
        memories=result["memories"],
        reflection_summary=result["reflection"],
    )


@app.post("/api/memories/search", response_model=MemoryExplorerResponse)
async def search_memories(payload: MemorySearchRequest) -> MemoryExplorerResponse:
    """Run semantic search (Hindsight Recall) across a project's memory bank."""
    clean_project = payload.project_name.strip() or "default"
    result = await memory_service.semantic_search_memories(
        project_name=clean_project,
        query=payload.query.strip(),
    )
    return MemoryExplorerResponse(
        project_name=clean_project,
        bank_id=result["bank_id"],
        available=result["available"],
        error=result["error"],
        total=result["total"],
        memories=result["memories"],
        reflection_summary=result["reflection"],
    )
