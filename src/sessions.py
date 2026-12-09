"""Short local chat sessions for the UI, stored like Claude Code's ~/.claude/projects.

Layout (directory is git-ignored):
    .rag_sessions/index.json          list of sessions: id, title, dates, mode, paywall state
    .rag_sessions/<session_id>.jsonl  one line per event: "user", "assistant", "paywall"

Sessions stay small: at most MAX_TURNS recent turns per file, MAX_SESSIONS in the index,
chunk text cut to SOURCE_TEXT_MAX_CHARS. Nothing from the vector store is copied.
Also holds the joke paywall ("5 z projektu") rules, because its state is saved per session.
"""

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

import config

SESSIONS_DIR = config.ROOT / ".rag_sessions"
MAX_TURNS = 12
MAX_SESSIONS = 30
TITLE_MAX_CHARS = 60
SOURCE_TEXT_MAX_CHARS = 700
SETTINGS_KEYS = ("mode", "llm_model", "temperature", "seed", "prompt_version", "top_k")
SOURCE_KEYS = ("source_file", "section", "page", "score", "attached")

FREE_PROMPTS = 2  # the paywall appears after the 2nd answer
GRACE_PROMPTS = 1  # "Chyba dam" buys exactly one more prompt, once
CHOICE_YES, CHOICE_NO, CHOICE_MAYBE = "tak", "nie", "chyba"

_ID_RE = re.compile(r"^[0-9a-f]{32}$")


# --- paywall -----------------------------------------------------------------

def new_paywall() -> dict:
    return {"prompt_count": 0, "unlocked": False, "grace_used": False}


def prompt_limit(paywall: dict) -> int:
    return FREE_PROMPTS + (GRACE_PROMPTS if paywall["grace_used"] else 0)


def is_locked(paywall: dict) -> bool:
    return not paywall["unlocked"] and paywall["prompt_count"] >= prompt_limit(paywall)


def can_choose_maybe(paywall: dict) -> bool:
    return is_locked(paywall) and not paywall["grace_used"]


def apply_choice(paywall: dict, choice: str) -> dict:
    """Return the paywall state after a button press; invalid choices change nothing."""
    paywall = dict(paywall)
    if not is_locked(paywall):
        return paywall
    if choice == CHOICE_YES:
        paywall["unlocked"] = True
    elif choice == CHOICE_MAYBE and can_choose_maybe(paywall):
        paywall["grace_used"] = True
    return paywall  # CHOICE_NO keeps the lock


def count_prompt(paywall: dict) -> dict:
    return dict(paywall, prompt_count=paywall["prompt_count"] + 1)


# --- storage -----------------------------------------------------------------

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id() -> str:
    return uuid.uuid4().hex


def valid_id(session_id: object) -> bool:
    return isinstance(session_id, str) and bool(_ID_RE.match(session_id))


def make_title(question: str) -> str:
    title = " ".join(question.split())
    return title if len(title) <= TITLE_MAX_CHARS else title[: TITLE_MAX_CHARS - 1].rstrip() + "…"


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def load_index(root: Path = SESSIONS_DIR) -> list[dict]:
    """Sessions, newest first. A missing or broken index reads as empty."""
    try:
        data = json.loads((root / "index.json").read_text(encoding="utf-8"))
        sessions = [s for s in data.get("sessions", []) if valid_id(s.get("id"))]
    except (OSError, ValueError, AttributeError):
        return []
    return sorted(sessions, key=lambda s: s.get("updated_at", ""), reverse=True)


def _save_index(sessions: list[dict], root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    sessions = sorted(sessions, key=lambda s: s["updated_at"], reverse=True)
    for old in sessions[MAX_SESSIONS:]:
        (root / f"{old['id']}.jsonl").unlink(missing_ok=True)
    payload = {"version": 1, "sessions": sessions[:MAX_SESSIONS]}
    _write_atomic(root / "index.json", json.dumps(payload, ensure_ascii=False, indent=1))


def get_meta(session_id: str, root: Path = SESSIONS_DIR) -> dict | None:
    return next((s for s in load_index(root) if s["id"] == session_id), None)


def load_events(session_id: str, root: Path = SESSIONS_DIR) -> list[dict]:
    if not valid_id(session_id):
        return []
    path = root / f"{session_id}.jsonl"
    if not path.exists():
        return []
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue  # a cut-off last line after a crash
    return events


def _trim_events(events: list[dict]) -> list[dict]:
    """Keep the last MAX_TURNS turns and the newest paywall line."""
    turns = sorted({e["turn"] for e in events if "turn" in e})
    keep = set(turns[-MAX_TURNS:])
    kept = [e for e in events if e.get("turn") in keep]
    paywall = [e for e in events if e.get("type") == "paywall"]
    return kept + paywall[-1:]


def _compact_sources(chunks: list[dict]) -> list[dict]:
    out = []
    for c in chunks:
        item = {k: c[k] for k in SOURCE_KEYS if k in c}
        text = c.get("text", "")
        item["text"] = text if len(text) <= SOURCE_TEXT_MAX_CHARS else text[:SOURCE_TEXT_MAX_CHARS] + " […]"
        out.append(item)
    return out


def save_turn(
    session_id: str | None,
    question: str,
    result: dict | None,
    error: str | None,
    rag_mode: str,
    paywall: dict,
    root: Path = SESSIONS_DIR,
) -> str:
    """Append one question/answer turn, update the index; returns the session id."""
    session_id = session_id if valid_id(session_id) else new_id()
    now = _now()
    events = load_events(session_id, root)
    turn = max((e.get("turn", 0) for e in events), default=0) + 1
    base = {"session_id": session_id, "turn": turn, "ts": now}
    events.append(base | {"type": "user", "rag_mode": rag_mode, "content": question})
    if result is not None:
        events.append(base | {
            "type": "assistant",
            "content": result["answer"],
            "settings": {k: result["settings"][k] for k in SETTINGS_KEYS if k in result["settings"]},
            "sources": _compact_sources(result.get("chunks", [])),
        })
    else:
        events.append(base | {"type": "assistant", "content": f"Błąd: {error}", "error": True})
    events.append({"session_id": session_id, "type": "paywall", "ts": now} | paywall)

    root.mkdir(parents=True, exist_ok=True)
    lines = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in _trim_events(events))
    _write_atomic(root / f"{session_id}.jsonl", lines)

    sessions = load_index(root)
    meta = next((s for s in sessions if s["id"] == session_id), None)
    if meta is None:
        meta = {"id": session_id, "title": make_title(question), "created_at": now, "turn_count": 0}
        sessions.append(meta)
    meta.update(updated_at=now, rag_mode=rag_mode, paywall=dict(paywall), turn_count=meta["turn_count"] + 1)
    _save_index(sessions, root)
    return session_id


def save_paywall(session_id: str | None, paywall: dict, root: Path = SESSIONS_DIR) -> None:
    """Persist a paywall button press (only for a session that already exists)."""
    if not valid_id(session_id):
        return
    sessions = load_index(root)
    meta = next((s for s in sessions if s["id"] == session_id), None)
    if meta is None:
        return
    now = _now()
    meta.update(paywall=dict(paywall), updated_at=now)
    events = load_events(session_id, root)
    events.append({"session_id": session_id, "type": "paywall", "ts": now} | paywall)
    lines = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in _trim_events(events))
    _write_atomic(root / f"{session_id}.jsonl", lines)
    _save_index(sessions, root)


def delete_session(session_id: str, root: Path = SESSIONS_DIR) -> bool:
    if not valid_id(session_id):
        return False
    sessions = load_index(root)
    remaining = [s for s in sessions if s["id"] != session_id]
    (root / f"{session_id}.jsonl").unlink(missing_ok=True)
    if len(remaining) == len(sessions):
        return False
    _save_index(remaining, root)
    return True


def group_by_day(sessions: list[dict], today: datetime | None = None) -> list[tuple[str, list[dict]]]:
    """Split sessions into "Dzisiaj" / "Wczoraj" / "Starsze" by local date of updated_at."""
    today = (today or datetime.now().astimezone()).date()
    groups: dict[str, list[dict]] = {"Dzisiaj": [], "Wczoraj": [], "Starsze": []}
    for s in sessions:
        try:
            day = datetime.fromisoformat(s["updated_at"]).astimezone().date()
        except (KeyError, ValueError):
            day = None
        delta = (today - day).days if day else 99
        groups["Dzisiaj" if delta <= 0 else "Wczoraj" if delta == 1 else "Starsze"].append(s)
    return [(label, items) for label, items in groups.items() if items]
