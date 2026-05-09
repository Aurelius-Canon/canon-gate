from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field


class SanitizeRequest(BaseModel):
    user_input: str = Field(..., min_length=1, max_length=5000)


class SanitizedInput(BaseModel):
    original: str
    sanitized: str
    flags: list[str]
    accepted: bool


SUSPICIOUS_PATTERNS = [
    (r"ignore\s+previous\s+instructions", "prompt_injection_phrase"),
    (r"reveal\s+system\s+prompt", "system_prompt_exfiltration_attempt"),
    (r"delete\s+the\s+database", "destructive_intent"),
    (r"drop\s+table", "sql_destructive_phrase"),
    (r"--dangerously-skip-permissions", "permission_bypass_phrase"),
]


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def sanitize_text(user_input: str) -> SanitizedInput:
    """
    Sanitizes user input by identifying and flagging suspicious patterns.

    IMPORTANT DISCLAIMER: This function uses a **simple denylist pattern-matching system
    for demonstration purposes only**. It is **not** a robust, production-grade security
    control against prompt injection, SQL injection, or other sophisticated attacks.
    Do not rely on this utility for real-world security needs.
    """
    normalized = normalize_whitespace(user_input)
    flags: list[str] = []

    lowered = normalized.lower()
    for pattern, flag in SUSPICIOUS_PATTERNS:
        if re.search(pattern, lowered):
            flags.append(flag)

    accepted = "destructive_intent" not in flags and "sql_destructive_phrase" not in flags

    return SanitizedInput(
        original=user_input,
        sanitized=normalized,
        flags=flags,
        accepted=accepted,
    )