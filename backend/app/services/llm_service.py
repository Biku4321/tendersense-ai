"""
LLM Service
-----------
Thin wrapper around the Google Gemini API.
All prompts are kept here — separated from business logic.
"""

import json
import logging
from typing import Any

import google.generativeai as genai

from app.config import settings

logger = logging.getLogger(__name__)

MODEL = "gemini-2.5-flash-lite"


def _get_client() -> genai.GenerativeModel:
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add it to your .env file."
        )
    genai.configure(api_key=settings.gemini_api_key)
    return genai.GenerativeModel(
        model_name=MODEL,
        generation_config=genai.GenerationConfig(
            temperature=0.1,        # Low temp for deterministic extraction
            max_output_tokens=4096,
        ),
    )


def call_llm(system_prompt: str, user_prompt: str, expect_json: bool = False) -> str:
    """
    Single-turn LLM call.
    Gemini takes system + user as a combined prompt.
    If expect_json=True, strips markdown fences before returning.
    """
    model = _get_client()

    # Gemini combines system + user into one turn
    full_prompt = f"{system_prompt}\n\n{user_prompt}"

    response = model.generate_content(full_prompt)
    raw = response.text

    if expect_json:
        # Strip ```json ... ``` fences if present
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
            raw = raw.rsplit("```", 1)[0]
        raw = raw.strip()

    return raw


def call_llm_json(system_prompt: str, user_prompt: str) -> Any:
    """Call LLM and parse the response as JSON. Raises ValueError on parse failure."""
    raw = call_llm(system_prompt, user_prompt, expect_json=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error(f"LLM returned invalid JSON: {e}\nRaw response:\n{raw[:500]}")
        raise ValueError(f"LLM response was not valid JSON: {e}")
