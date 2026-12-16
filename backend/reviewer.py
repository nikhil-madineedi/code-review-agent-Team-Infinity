"""Groq AI integration for memory-aware, structured JSON code reviews."""

import json
import os
from typing import Any, Optional
from groq import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AsyncGroq,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
)
from schemas import AIReviewPayload


DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = (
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


class GroqServiceError(Exception):
    """Sanitized exception carrying an HTTP status code for Groq failures."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def get_groq_model() -> str:
    """Return GROQ_MODEL from the environment, falling back to DEFAULT_GROQ_MODEL."""
    configured = os.getenv("GROQ_MODEL", "").strip()
    return configured if configured else DEFAULT_GROQ_MODEL


def is_groq_configured() -> bool:
    """Return True when GROQ_API_KEY is set."""
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def _build_memory_context_block(
    retrieved_memories: list[dict[str, Any]],
    reflection_summary: Optional[str],
) -> str:
    """Format Hindsight reflection and recalled memories into a prompt section."""
    sections: list[str] = []
    if reflection_summary:
        sections.append(f"Team Reflection Summary:\n{reflection_summary}")
    if retrieved_memories:
        lines = [
            f"{idx}. [{mem.get('context') or 'memory'}] {mem.get('text', '')}"
            for idx, mem in enumerate(retrieved_memories, start=1)
        ]
        sections.append("Retrieved Hindsight Memories:\n" + "\n".join(lines))
    if not sections:
        return "No prior team memories were retrieved for this project yet."
    return "\n\n".join(sections)


def _extract_json_object(raw_text: str) -> str:
    """Strip optional markdown code fences and isolate the outer JSON object."""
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
    """Send code and Hindsight context to Groq and validate the structured JSON review."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise GroqServiceError("GROQ_API_KEY is not configured in backend/.env.", status_code=502)

    model_name = get_groq_model()
    memory_block = _build_memory_context_block(retrieved_memories, reflection_summary)

    # Prefix each line with its line number so Groq can reference exact lines accurately.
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

    client = AsyncGroq(api_key=api_key, timeout=45.0)
    try:
        completion = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            response_format={"type": "json_object"},
        )
    except AuthenticationError as exc:
        raise GroqServiceError(
            "Groq API authentication failed. Check GROQ_API_KEY in backend/.env.",
            status_code=502,
        ) from exc
    except PermissionDeniedError as exc:
        raise GroqServiceError(
            "Groq API access denied. Verify your GROQ_API_KEY permissions.",
            status_code=502,
        ) from exc
    except RateLimitError as exc:
        raise GroqServiceError(
            "Groq API rate limit reached. Please wait a moment and try again.",
            status_code=429,
        ) from exc
    except (NotFoundError, BadRequestError, UnprocessableEntityError) as exc:
        raise GroqServiceError(
            f"Invalid Groq model or request configuration for model '{model_name}'. Check GROQ_MODEL in backend/.env.",
            status_code=400,
        ) from exc
    except APITimeoutError as exc:
        raise GroqServiceError(
            "Groq API request timed out. Please try again.",
            status_code=504,
        ) from exc
    except APIConnectionError as exc:
        raise GroqServiceError(
            "Unable to connect to the Groq API. Check your network connection.",
            status_code=502,
        ) from exc
    except APIStatusError as exc:
        raise GroqServiceError(
            f"Groq API returned status {exc.status_code}. Please try again.",
            status_code=502,
        ) from exc
    except APIError as exc:
        raise GroqServiceError(
            "Groq API encountered an unexpected error.",
            status_code=502,
        ) from exc
    finally:
        await client.close()

    if not completion.choices:
        raise GroqServiceError("Groq returned no completion choices.", status_code=502)

    raw_content = completion.choices[0].message.content or ""
    if not raw_content.strip():
        raise GroqServiceError("Groq returned an empty response.", status_code=502)

    json_text = _extract_json_object(raw_content)
    try:
        parsed_data = json.loads(json_text)
        return AIReviewPayload.model_validate(parsed_data)
    except Exception as exc:
        raise GroqServiceError(
            "Groq response did not match the expected structured review JSON format.",
            status_code=502,
        ) from exc
