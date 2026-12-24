import hashlib
import json
from pathlib import Path


STATE_DIR = Path.home() / ".codex" / "hook-state"


def get_state_path(session_id: str) -> Path:
    session_key = hashlib.sha256(
        session_id.encode("utf-8")
    ).hexdigest()

    return STATE_DIR / f"{session_key}.json"


def save_state(session_id: str, state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    get_state_path(session_id).write_text(
        json.dumps(
            state,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )


def load_state(session_id: str) -> dict:
    return json.loads(
        get_state_path(session_id).read_text(
            encoding="utf-8"
        )
    )