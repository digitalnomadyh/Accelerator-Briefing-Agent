# memory.py
# Lightweight JSON-based memory — stores past updates per audience
# Gives Claude continuity of narrative across weekly/sprint updates

import json
from pathlib import Path
from datetime import datetime

MEMORY_DIR = Path(__file__).parent / "memory"
MEMORY_FILE = MEMORY_DIR / "updates.json"
MAX_ENTRIES_PER_AUDIENCE = 10  # Keep last 10 updates per audience


def save_update(audience: str, raw_update: str, draft: str) -> None:
    """Persist a finalized draft to memory for future continuity."""
    data = _load_all()
    entry = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "summary": raw_update[:300].strip(),
        "draft": draft,
    }
    data.setdefault(audience, []).append(entry)
    # Rolling window — don't let memory grow unbounded
    data[audience] = data[audience][-MAX_ENTRIES_PER_AUDIENCE:]
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    MEMORY_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def load_recent_updates(audience: str, limit: int = 3) -> list[dict]:
    """Return the most recent N updates for a given audience."""
    return _load_all().get(audience, [])[-limit:]


def get_update_count(audience: str) -> int:
    """Return total saved updates count for an audience."""
    return len(_load_all().get(audience, []))


def get_all_counts() -> dict[str, int]:
    """Return saved update counts for all audiences."""
    data = _load_all()
    return {audience: len(entries) for audience, entries in data.items()}


def clear_audience_memory(audience: str) -> None:
    """Delete all saved updates for one audience."""
    data = _load_all()
    if audience in data:
        del data[audience]
        MEMORY_FILE.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )


def _load_all() -> dict:
    """Internal: load the full memory JSON."""
    if not MEMORY_FILE.exists():
        return {}
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
