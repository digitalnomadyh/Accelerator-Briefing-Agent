# agent.py
# Core Groq API logic — generates 5 audience briefings in parallel
# Model: llama-3.3-70b-versatile (fast, high quality)

import os
from concurrent.futures import ThreadPoolExecutor, as_completed

from groq import Groq, AuthenticationError, APIConnectionError

from personas import PERSONAS
from memory import load_recent_updates


def _get_client() -> Groq:
    """Create Groq client — reads GROQ_API_KEY from env."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not set. "
            "Add it to your .env file or enter it in the sidebar. "
            "Get a free key at console.groq.com"
        )
    return Groq(api_key=api_key)


def _build_org_block(org_context: dict | None) -> str:
    """Build an organisation context block to prepend to each user message."""
    if not org_context:
        return ""
    lines = ["ORGANISATION CONTEXT (use this to personalise your response):"]
    field_labels = {
        "name":        "Organisation",
        "programme":   "Programme name",
        "duration":    "Programme duration",
        "geographies": "Geographies",
        "tools":       "Tools used",
        "model":       "Delivery model",
        "notes":       "Additional context",
    }
    for key, label in field_labels.items():
        if org_context.get(key):
            lines.append(f"  - {label}: {org_context[key]}")
    return "\n".join(lines) + "\n\n"


def _call_groq(
    client: Groq,
    audience_name: str,
    persona: dict,
    raw_update: str,
    org_context: dict | None = None,
) -> tuple[str, str]:
    """
    Call Groq for a single audience. Returns (audience_name, draft_text).
    """
    # Build continuity context from memory
    history = load_recent_updates(audience_name, limit=3)
    if history:
        history_lines = "\n".join(
            f"  [{entry['date']}] {entry['summary'][:200]}"
            for entry in history
        )
        history_block = f"PREVIOUS UPDATES (for narrative continuity):\n{history_lines}\n\n"
    else:
        history_block = "PREVIOUS UPDATES: None yet — this is the first update.\n\n"

    org_block = _build_org_block(org_context)

    user_message = (
        f"{org_block}"
        f"{history_block}"
        "---\n\n"
        f"RAW UPDATE TO TRANSFORM:\n{raw_update}\n\n"
        f"Please write the communication for: {audience_name}"
    )

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=1024,
        messages=[
            {"role": "system", "content": persona["system_prompt"]},
            {"role": "user",   "content": user_message},
        ],
    )
    return audience_name, response.choices[0].message.content


def generate_briefings(
    raw_update: str,
    org_context: dict | None = None,
) -> dict[str, str]:
    """
    Generate all 5 audience briefings in parallel.

    Args:
        raw_update:  The raw status update / brain-dump.
        org_context: Optional dict with keys: name, programme, duration,
                     geographies, tools, model, notes.

    Returns:
        Dict of {audience_name: draft_text}, in PERSONAS display order.
    """
    if not raw_update.strip():
        raise ValueError("Raw update cannot be empty.")

    client = _get_client()
    results: dict[str, str] = {}

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(
                _call_groq, client, name, persona, raw_update, org_context
            ): name
            for name, persona in PERSONAS.items()
        }
        for future in as_completed(futures):
            audience_name = futures[future]
            try:
                name, draft = future.result()
                results[name] = draft
            except Exception as exc:
                results[audience_name] = (
                    f"⚠️ Error generating briefing: {exc}\n\n"
                    "Please check your Groq API key and try again."
                )

    return {name: results[name] for name in PERSONAS if name in results}


def check_api_connection() -> tuple[bool, str]:
    """Test Groq API connectivity. Returns (success: bool, message: str)."""
    try:
        client = _get_client()
        client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            max_tokens=5,
            messages=[{"role": "user", "content": "Hi"}],
        )
        return True, "Connected to Groq ⚡"
    except ValueError as e:
        return False, str(e)
    except AuthenticationError:
        return False, "Invalid Groq API key — check your .env file"
    except APIConnectionError:
        return False, "Cannot reach Groq API — check your internet connection"
    except Exception as e:
        return False, f"Connection error: {e}"
