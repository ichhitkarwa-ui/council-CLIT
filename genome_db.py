"""Prompt genome persistence — saves winning prompts across sessions."""

import json
import os
from pathlib import Path
from config import GENOME_DB_PATH


def _get_db_path() -> Path:
    """Get the genome database file path, creating dirs if needed."""
    p = Path(os.path.expanduser(GENOME_DB_PATH))
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load_genome_db() -> list[dict]:
    """Load the full genome database."""
    p = _get_db_path()
    if not p.exists():
        return []
    try:
        with open(p, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


def save_winner(agent_name: str, system_prompt: str, avg_score: float, question: str):
    """Save a winning agent's prompt to the genome database."""
    db = load_genome_db()
    entry = {
        "agent_name": agent_name,
        "system_prompt": system_prompt,
        "avg_score": round(avg_score, 2),
        "question_snippet": question[:100],
    }
    db.append(entry)

    # Keep only the top 50 entries by score
    db.sort(key=lambda x: x.get("avg_score", 0), reverse=True)
    db = db[:50]

    p = _get_db_path()
    with open(p, "w") as f:
        json.dump(db, f, indent=2)


def save_mutant(agent_name: str, system_prompt: str, parent_names: list[str]):
    """Save a mutant prompt to the genome database."""
    db = load_genome_db()
    entry = {
        "agent_name": agent_name,
        "system_prompt": system_prompt,
        "avg_score": 0,
        "parents": parent_names,
        "is_mutant": True,
    }
    db.append(entry)
    db = db[:50]

    p = _get_db_path()
    with open(p, "w") as f:
        json.dump(db, f, indent=2)


def load_top_prompts(n: int = 3) -> list[dict]:
    """Return the top N historically best prompts."""
    db = load_genome_db()
    # Filter out mutants with score 0 (untested)
    scored = [e for e in db if e.get("avg_score", 0) > 0]
    scored.sort(key=lambda x: x["avg_score"], reverse=True)
    return scored[:n]


def get_history_summary() -> str:
    """Return a human-readable summary of the genome database."""
    db = load_genome_db()
    if not db:
        return "No genome history yet. Run a council session first."

    lines = [f"📊 Genome Database: {len(db)} entries\n"]
    top = load_top_prompts(5)
    if top:
        lines.append("🏆 Top performers:")
        for i, entry in enumerate(top, 1):
            lines.append(
                f"  {i}. {entry['agent_name']} — score: {entry['avg_score']}"
            )
            lines.append(f"     Q: {entry.get('question_snippet', 'N/A')}")
    return "\n".join(lines)
