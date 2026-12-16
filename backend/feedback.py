from typing import Any
import database
from hindsight_memory import HindsightMemoryService


def _build_feedback_memory_content(
    project_name: str,
    language: str,
    issue: dict[str, Any],
    action: str,
    explanation: str,
    prior_count: int,
) -> tuple[str, str, list[str]]:
    title = issue.get("title", "Code Review Finding")
    category = issue.get("category", "Code Quality")
    severity = issue.get("severity", "Medium")
    clean_explanation = explanation.strip() or "No additional developer explanation provided."
    lang_tag = language.lower().replace("+", "plus")

    if action == "Reject":
        content = (
            f"Team preference for project '{project_name}' ({language}): Developer REJECTED "
            f"review suggestion '{title}' (category: {category}, severity: {severity}). "
            f"Developer explanation: {clean_explanation}. "
            f"Do not repeat unwanted suggestions like this in future {language} reviews when "
            f"they conflict with this stated preference."
        )
        context = "developer-feedback-rejected"
        tags = ["feedback", "rejected", "preference", lang_tag]
    elif action == "Accept":
        frequency_note = (
            "This issue has been accepted multiple times and represents a recurring coding mistake to watch for."
            if prior_count >= 1
            else "Developer confirmed this finding is useful for this codebase."
        )
        content = (
            f"Accepted code review feedback for project '{project_name}' ({language}): "
            f"Developer ACCEPTED suggestion '{title}' (category: {category}, severity: {severity}). "
            f"Developer note: {clean_explanation}. {frequency_note}"
        )
        context = "developer-feedback-accepted"
        tags = ["feedback", "accepted", lang_tag]
    elif action == "Not relevant":
        content = (
            f"Contextual feedback for project '{project_name}' ({language}): "
            f"Developer marked '{title}' as NOT RELEVANT in this specific context. "
            f"Explanation: {clean_explanation}. "
            f"Treat this as situational feedback rather than a permanent rule unless repeated across reviews."
        )
        context = "developer-feedback-not-relevant"
        tags = ["feedback", "not-relevant", lang_tag]
    else:
        content = (
            f"Handled convention for project '{project_name}' ({language}): "
            f"Developer marked '{title}' as ALREADY HANDLED. "
            f"Explanation: {clean_explanation}. "
            f"Check whether existing team tooling or architecture already addresses this before flagging."
        )
        context = "developer-feedback-already-handled"
        tags = ["feedback", "already-handled", lang_tag]

    return content, context, tags


async def process_developer_feedback(
    review_id: int,
    issue_index: int,
    action: str,
    explanation: str,
    memory_service: HindsightMemoryService,
) -> dict[str, Any]:
    review = database.get_review_by_id(review_id)
    if review is None:
        raise LookupError(f"Review {review_id} not found.")

    issues = review["issues"]
    if issue_index < 0 or issue_index >= len(issues):
        raise ValueError(f"Issue index {issue_index} is out of range for review {review_id}.")

    issue = issues[issue_index]
    issue_title = issue.get("title", f"Issue #{issue_index + 1}")
    project_name = review["project_name"]
    language = review["language"]

    prior_count = database.count_similar_feedback(project_name, issue_title, action)
    content, context, tags = _build_feedback_memory_content(
        project_name=project_name,
        language=language,
        issue=issue,
        action=action,
        explanation=explanation,
        prior_count=prior_count,
    )

    retain_result = await memory_service.retain_memory(
        project_name=project_name,
        content=content,
        context=context,
        tags=tags,
        metadata={
            "project": project_name,
            "language": language,
            "action": action,
            "issue_title": issue_title,
        },
    )

    repeated_pattern_retained = False
    if retain_result["saved"] and action == "Accept" and prior_count >= 1:
        pattern_content = (
            f"Repeated coding mistake in project '{project_name}' ({language}): "
            f"'{issue_title}' has been flagged and accepted {prior_count + 1} times. "
            f"Prioritize catching this pattern early in future {language} reviews."
        )
        pattern_res = await memory_service.retain_memory(
            project_name=project_name,
            content=pattern_content,
            context="repeated-coding-mistake",
            tags=["repeated-mistake", language.lower().replace("+", "plus")],
            metadata={"project": project_name, "language": language, "issue_title": issue_title},
        )
        repeated_pattern_retained = bool(pattern_res["saved"])

    feedback_record = database.create_feedback(
        review_id=review_id,
        issue_index=issue_index,
        issue_title=issue_title,
        action=action,
        explanation=explanation.strip(),
        memory_saved=bool(retain_result["saved"]),
        memory_error=retain_result["error"],
    )

    return {
        "feedback": feedback_record,
        "bank_id": retain_result["bank_id"],
        "memory_saved": bool(retain_result["saved"]),
        "memory_error": retain_result["error"],
        "repeated_pattern_retained": repeated_pattern_retained,
    }
