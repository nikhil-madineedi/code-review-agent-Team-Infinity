import json
import os
from typing import Any, Optional
from groq import AsyncGroq
from schemas import AIReviewPayload


DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"


def get_groq_model() -> str:
    configured = os.getenv("GROQ_MODEL", "").strip()
    return configured if configured else DEFAULT_GROQ_MODEL


def is_groq_configured() -> bool:
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def _build_memory_context_block(
    retrieved_memories: list[dict[str, Any]],
    reflection_summary: Optional[str],
) -> str:
    sections: list[str] = []
    if reflection_summary:
        sections.append(f"Team Reflection Summary:\n{reflection_summary}")
    if retrieved_memories:
        lines = []
        for idx, mem in enumerate(retrieved_memories, start=1):
            ctx = mem.get("context") or "memory"
            lines.append(f"{idx}. [{ctx}] {mem.get('text', '')}")
        sections.append("Retrieved Hindsight Memories:\n" + "\n".join(lines))
    if not sections:
        return "No prior team memories were retrieved for this project yet."
    return "\n\n".join(sections)


def _extract_json_object(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2:
            lines = lines[1:]
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


async def analyze_code_with_groq(
    project_name: str,
    language: str,
    code: str,
    retrieved_memories: list[dict[str, Any]],
    reflection_summary: Optional[str],
) -> AIReviewPayload:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured in backend/.env.")

    model_name = get_groq_model()
    memory_block = _build_memory_context_block(retrieved_memories, reflection_summary)

    system_prompt = (
        "You are CodeMind AI, an experienced software engineer conducting a precise, "
        "helpful code review tailored to a specific team's standards and memory.\n\n"
        "Analyze the submitted code for:\n"
        "- Bugs and logical errors\n"
        "- Security vulnerabilities\n"
        "- Code quality problems\n"
        "- Readability issues\n"
        "- Performance concerns\n"
        "- Violations of team coding standards\n\n"
        "CRITICAL RULES:\n"
        "1. Do NOT invent problems when the code is correct. If no significant issues exist, "
        "set no_significant_issues to true and return an empty issues list [].\n"
        "2. Strictly respect the team's Hindsight memories and preferences provided below. "
        "If a memory indicates the team rejected a type of suggestion (for example, using Black "
        "or another formatter and rejecting manual formatting comments), DO NOT repeat that suggestion.\n"
        "3. Distinguish temporary one-off contextual notes from repeated or explicitly stated team rules.\n"
        "4. Return ONLY a valid JSON object matching this exact structure:\n"
        "{\n"
        '  "summary": "Brief overall assessment of the code",\n'
        '  "no_significant_issues": false,\n'
        '  "issues": [\n'
        "    {\n"
        '      "title": "Short issue title",\n'
        '      "severity": "Critical" | "High" | "Medium" | "Low",\n'
        '      "category": "Bug" | "Security" | "Code Quality" | "Readability" | "Performance" | "Team Standard",\n'
        '      "explanation": "Clear explanation of the problem",\n'
        '      "snippet_or_line": "Line number or short code snippet",\n'
        '      "suggested_improvement": "Concrete fix or improved code",\n'
        '      "reason": "Why this change improves the code or aligns with team standards"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    numbered_lines = "\n".join(
        f"{idx}: {line}" for idx, line in enumerate(code.splitlines(), start=1)
    )

    user_prompt = (
        f"Project/Team: {project_name}\n"
        f"Programming Language: {language}\n\n"
        f"{memory_block}\n\n"
        f"Submitted Code (with line numbers):\n"
        f"```{language.lower()}\n{numbered_lines}\n```"
    )

    client = AsyncGroq(api_key=api_key)
    try:
        completion = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            response_format={"type": "json_object"},
        )
    finally:
        await client.close()

    raw_content = completion.choices[0].message.content or ""
    if not raw_content.strip():
        raise RuntimeError("Groq returned an empty response.")

    json_text = _extract_json_object(raw_content)
    try:
        parsed_data = json.loads(json_text)
        return AIReviewPayload.model_validate(parsed_data)
    except Exception as exc:
        raise RuntimeError(f"Failed to validate structured review JSON from Groq: {exc}") from exc
