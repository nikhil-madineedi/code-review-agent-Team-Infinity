"""Wrapper around the official Hindsight Python SDK (hindsight-client).

Handles the four core memory operations used by CodeMind AI:
- Bank creation/selection per team or project (acreate_bank)
- Retain: saving team standards and developer feedback (aretain)
- Recall: retrieving relevant memories before a review or search (arecall)
- Reflect: synthesizing standing preferences vs. one-off notes (areflect)
"""

import os
import re
from typing import Any, Optional
from hindsight_client import Hindsight


def slugify_name(name: str) -> str:
    """Turn a project or team name into a URL-safe lowercase slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return cleaned or "default"


def build_bank_id(project_name: str) -> str:
    """Build a consistent Hindsight bank identifier for a given team or project."""
    configured_bank = os.getenv("HINDSIGHT_BANK_ID", "").strip()
    slug = slugify_name(project_name)
    if configured_bank:
        if slug == "default" or slug == slugify_name(configured_bank):
            return configured_bank
        return f"{configured_bank}-{slug}"
    return f"codemind-{slug}"


def _extract_recall_score(scores: Any) -> Optional[float]:
    """Read the final relevance score from Hindsight's RecallScores object."""
    if scores is None:
        return None
    final_score = getattr(scores, "final", None)
    if isinstance(final_score, (int, float)):
        return float(final_score)
    if isinstance(scores, dict):
        numeric_scores = [v for v in scores.values() if isinstance(v, (int, float))]
        if numeric_scores:
            return float(max(numeric_scores))
    return None


def _sanitize_error(exc: Exception) -> str:
    """Return a short single-line error message without exposing stack traces."""
    message = str(exc).strip()
    if not message:
        return exc.__class__.__name__
    return message.splitlines()[0][:300]


def _derive_reason_useful(
    context: Optional[str],
    tags: list[str],
    memory_type: str,
    score: Optional[float],
) -> str:
    """Build a human-readable explanation of why a memory matched."""
    parts: list[str] = []
    if context:
        parts.append(f"Context: {context}")
    if tags:
        parts.append(f"Tags: {', '.join(tags)}")
    if memory_type:
        parts.append(f"Type: {memory_type}")
    if score is not None:
        parts.append(f"Relevance: {score:.2f}")
    return " | ".join(parts) if parts else "Matched semantic review context"


def _format_recall_results(results: list[Any]) -> list[dict[str, Any]]:
    """Convert Hindsight RecallResult objects into frontend-ready dictionaries."""
    memories: list[dict[str, Any]] = []
    for item in results:
        score_val = _extract_recall_score(item.scores)
        tags = list(item.tags or [])
        memory_type = item.type or "experience"
        memories.append(
            {
                "id": item.id,
                "text": item.text or "",
                "memory_type": memory_type,
                "context": item.context,
                "tags": tags,
                "reason_useful": _derive_reason_useful(item.context, tags, memory_type, score_val),
                "score": score_val,
                "created_at": item.mentioned_at,
            }
        )
    return memories


class HindsightMemoryService:
    """Async service layer for communicating with Hindsight Cloud."""

    def __init__(self) -> None:
        # Track banks initialized in this process to avoid repeating acreate_bank calls.
        self._initialized_banks: set[str] = set()

    def _get_config(self) -> tuple[str, str]:
        base_url = os.getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.ai").strip()
        if not base_url:
            base_url = "https://api.hindsight.ai"
        api_key = os.getenv("HINDSIGHT_API_KEY", "").strip()
        return base_url, api_key

    def is_configured(self) -> bool:
        """Return True if a Hindsight API key is present in the environment."""
        _, api_key = self._get_config()
        return bool(api_key)

    def _create_client(self) -> Hindsight:
        base_url, api_key = self._get_config()
        return Hindsight(base_url=base_url, api_key=api_key or None, timeout=30.0)

    async def _ensure_bank(self, client: Hindsight, bank_id: str, project_name: str) -> None:
        """Create or update the project's memory bank with a reflection mission."""
        if bank_id in self._initialized_banks:
            return
        await client.acreate_bank(
            bank_id=bank_id,
            name=f"CodeMind AI - {project_name}",
            reflect_mission=(
                "Synthesize team coding standards, accepted review practices, "
                "explicitly rejected suggestions, and recurring code issues while "
                "distinguishing one-off context from permanent team rules."
            ),
        )
        self._initialized_banks.add(bank_id)

    async def _reflect_on_bank(
        self,
        client: Hindsight,
        bank_id: str,
        query: str,
        context: Optional[str] = None,
    ) -> Optional[str]:
        """Ask Hindsight Reflect to synthesize high-level patterns for a bank."""
        try:
            reflect_resp = await client.areflect(
                bank_id=bank_id,
                query=query,
                budget="low",
                context=context,
            )
            if reflect_resp.text and reflect_resp.text.strip():
                return reflect_resp.text.strip()
        except Exception:
            return None
        return None

    async def check_connection(self) -> dict[str, Any]:
        """Verify Hindsight Cloud connectivity and return its API version."""
        if not self.is_configured():
            return {
                "configured": False,
                "connected": False,
                "version": None,
                "error": "HINDSIGHT_API_KEY is not set in environment variables.",
            }
        client = self._create_client()
        try:
            version_resp = await client.aget_version()
            return {
                "configured": True,
                "connected": True,
                "version": version_resp.api_version,
                "error": None,
            }
        except Exception as exc:
            return {
                "configured": True,
                "connected": False,
                "version": None,
                "error": _sanitize_error(exc),
            }
        finally:
            await client.aclose()

    async def retain_memory(
        self,
        project_name: str,
        content: str,
        context: str,
        tags: list[str],
        metadata: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """Store a new memory (standard, preference, or feedback) in Hindsight."""
        bank_id = build_bank_id(project_name)
        if not self.is_configured():
            return {
                "saved": False,
                "bank_id": bank_id,
                "error": "HINDSIGHT_API_KEY is not configured.",
            }
        client = self._create_client()
        try:
            await self._ensure_bank(client, bank_id, project_name)
            response = await client.aretain(
                bank_id=bank_id,
                content=content,
                context=context,
                tags=tags,
                metadata=metadata,
            )
            if not response.success:
                return {
                    "saved": False,
                    "bank_id": bank_id,
                    "error": "Hindsight API did not confirm retain success.",
                }
            return {
                "saved": True,
                "bank_id": bank_id,
                "items_count": response.items_count,
                "error": None,
            }
        except Exception as exc:
            return {
                "saved": False,
                "bank_id": bank_id,
                "error": _sanitize_error(exc),
            }
        finally:
            await client.aclose()

    async def recall_and_reflect_for_review(
        self,
        project_name: str,
        language: str,
        code: str,
    ) -> dict[str, Any]:
        """Retrieve relevant memories and a synthesized reflection before reviewing code."""
        bank_id = build_bank_id(project_name)
        if not self.is_configured():
            return {
                "available": False,
                "bank_id": bank_id,
                "memories": [],
                "reflection": None,
                "error": "HINDSIGHT_API_KEY is not configured. Running review without Hindsight memory.",
            }

        query = (
            f"Coding standards, developer preferences, rejected review suggestions, "
            f"accepted practices, and recurring issues for {language} in project {project_name}. "
            f"Code context:\n{code[:1200]}"
        )
        client = self._create_client()
        try:
            await self._ensure_bank(client, bank_id, project_name)
            recall_resp = await client.arecall(
                bank_id=bank_id,
                query=query,
                budget="mid",
                max_tokens=2048,
                tags_match="any",
            )
            memories = _format_recall_results(recall_resp.results)

            # Only run Reflect when memories exist so empty banks don't waste an extra call.
            reflection_text: Optional[str] = None
            if memories:
                reflection_text = await self._reflect_on_bank(
                    client=client,
                    bank_id=bank_id,
                    query=(
                        f"Summarize persistent {language} coding standards, explicitly rejected "
                        f"suggestion categories, and repeated coding issues for project {project_name}. "
                        f"Distinguish permanent team preferences from one-off contextual notes."
                    ),
                    context=f"Preparing a {language} code review for project {project_name}.",
                )

            return {
                "available": True,
                "bank_id": bank_id,
                "memories": memories,
                "reflection": reflection_text,
                "error": None,
            }
        except Exception as exc:
            return {
                "available": False,
                "bank_id": bank_id,
                "memories": [],
                "reflection": None,
                "error": _sanitize_error(exc),
            }
        finally:
            await client.aclose()

    async def list_memories(
        self,
        project_name: str,
        search_query: Optional[str] = None,
        memory_type: Optional[str] = None,
        tags: Optional[list[str]] = None,
        include_reflection: bool = False,
        limit: int = 100,
    ) -> dict[str, Any]:
        """List stored memory units from Hindsight for Memory Explorer or Team Standards."""
        bank_id = build_bank_id(project_name)
        if not self.is_configured():
            return {
                "available": False,
                "bank_id": bank_id,
                "total": 0,
                "memories": [],
                "reflection": None,
                "error": "HINDSIGHT_API_KEY is not configured.",
            }
        client = self._create_client()
        try:
            await self._ensure_bank(client, bank_id, project_name)
            resp = await client.alist_memories(
                bank_id=bank_id,
                type=memory_type or None,
                search_query=search_query or None,
                tags=tags,
                limit=limit,
            )
            memories: list[dict[str, Any]] = []
            for item in resp.items:
                item_tags = list(item.tags or [])
                # MemoryUnitListItem exposes the unit category on `fact_type` and date as an ISO string.
                item_type = item.fact_type or "experience"
                created_at = item.var_date if isinstance(item.var_date, str) and item.var_date else None
                memories.append(
                    {
                        "id": item.id,
                        "text": item.text or "",
                        "memory_type": item_type,
                        "context": item.context,
                        "tags": item_tags,
                        "reason_useful": _derive_reason_useful(item.context, item_tags, item_type, None),
                        "score": None,
                        "created_at": created_at,
                    }
                )

            reflection_text: Optional[str] = None
            if include_reflection and memories:
                reflection_text = await self._reflect_on_bank(
                    client=client,
                    bank_id=bank_id,
                    query=(
                        f"Summarize the team's learned coding standards, accepted patterns, "
                        f"rejected review suggestions, and recurring issues for {project_name}."
                    ),
                )

            return {
                "available": True,
                "bank_id": bank_id,
                "total": resp.total,
                "memories": memories,
                "reflection": reflection_text,
                "error": None,
            }
        except Exception as exc:
            return {
                "available": False,
                "bank_id": bank_id,
                "total": 0,
                "memories": [],
                "reflection": None,
                "error": _sanitize_error(exc),
            }
        finally:
            await client.aclose()

    async def semantic_search_memories(
        self,
        project_name: str,
        query: str,
    ) -> dict[str, Any]:
        """Run semantic recall against a project's Hindsight bank."""
        bank_id = build_bank_id(project_name)
        if not self.is_configured():
            return {
                "available": False,
                "bank_id": bank_id,
                "total": 0,
                "memories": [],
                "reflection": None,
                "error": "HINDSIGHT_API_KEY is not configured.",
            }
        client = self._create_client()
        try:
            await self._ensure_bank(client, bank_id, project_name)
            resp = await client.arecall(
                bank_id=bank_id,
                query=query,
                budget="mid",
                max_tokens=2048,
            )
            memories = _format_recall_results(resp.results)
            return {
                "available": True,
                "bank_id": bank_id,
                "total": len(memories),
                "memories": memories,
                "reflection": None,
                "error": None,
            }
        except Exception as exc:
            return {
                "available": False,
                "bank_id": bank_id,
                "total": 0,
                "memories": [],
                "reflection": None,
                "error": _sanitize_error(exc),
            }
        finally:
            await client.aclose()

    async def count_memories_across_banks(self, bank_ids: list[str]) -> dict[str, Any]:
        """Sum stored memory counts across all known project banks for the Dashboard."""
        if not self.is_configured():
            return {
                "available": False,
                "count": None,
                "error": "HINDSIGHT_API_KEY is not configured.",
            }
        unique_banks = list(dict.fromkeys(bank_ids)) or [build_bank_id("default")]
        client = self._create_client()
        total_count = 0
        try:
            for bank_id in unique_banks:
                try:
                    resp = await client.alist_memories(bank_id=bank_id, limit=1)
                    total_count += int(resp.total)
                except Exception as exc:
                    err_text = str(exc)
                    if "404" in err_text or "not found" in err_text.lower():
                        continue
                    raise
            return {
                "available": True,
                "count": total_count,
                "error": None,
            }
        except Exception as exc:
            return {
                "available": False,
                "count": None,
                "error": _sanitize_error(exc),
            }
        finally:
            await client.aclose()
