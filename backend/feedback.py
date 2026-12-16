"""Developer feedback processing and Hindsight memory retention logic."""

from typing import Any
import database
from hindsight_memory import HindsightMemoryService


ACTION_METADATA = {
    "Reject": {
        "context": "developer-feedback-rejected",
        "tag": "rejected",
        "guidance": (
            "Do not repeat unwanted suggestions like this in future {language} reviews "
            "when they conflict with this stated preference."
        ),
    },
    "Accept": {
        "context": "developer-feedback-accepted",
        "tag": "accepted",
        "guidance": "Developer confirmed this finding is useful for this codebase.",
    },
    "Not relevant": {
        "context": "developer-feedback-not-relevant",
        "tag": "not-relevant",
        "guidance": (
            "Treat this as situational feedback rather than a permanent rule "
            "unless repeated across reviews."
        ),
    },
    "Already handled": {
        "context": "developer-feedback-already-handled",
        "tag": "already-handled",
        "guidance": (
            "Check whether existing team tooling or architecture already addresses "
            "this before flagging."
        ),
    },
}


def _build_feedback_memory_content(
    project_name: str,
    language: str,
    issue: dict[str, Any],
    action: str,
    explanation: str,
    prior_count: int,
) -> tuple[str, str, list[str]]:
    """Build the natural-language memory text, context, and tags for a feedback action."""
    title = issue.get("title", "Code Review Finding")
    category = issue.get("category", "Code Quality")
    severity = issue.get("severity", "Medium")
    clean_explanation = explanation.strip() or "No additional developer explanation provided."
    lang_tag = language.lower().replace("+", "plus")

    meta = ACTION_METADATA.get(action, ACTION_METADATA["Already handled"])
    guidance = meta["guidance"].format(language=language)

    # Upgrade repeated Accept feedback so Hindsight learns recurring team mistakes.
    if action == "Accept" and prior_count >= 1:
        guidance = (
            "This issue has been accepted multiple times and represents a recurring "
            "coding mistake to watch for."
        )

    content = (
        f"Feedback for project '{project_name}' ({language}): Developer marked "
        f"review suggestion '{title}' (category: {category}, severity: {severity}) as {action.upper()}. "
        f"Developer explanation: {clean_explanation}. {guidance}"
    )
    tags = ["feedback", meta["tag"], lang_tag]
    if action == "Reject":
        tags.append("preference")

    return content, meta["context"], tags


async def process_developer_feedback(
    review_id: int,
    issue_index: int,
    action: str,
    explanation: str,
    memory_service: HindsightMemoryService,
) -> dict[str, Any]:
    """Validate an issue index, retain the feedback in Hindsight, and log it in SQLite."""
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

    # If the same mistake was accepted in an earlier review too, retain an explicit recurring-mistake note.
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
