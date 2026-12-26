"""Count objection categories in call notes."""
import re
from collections import Counter

CATEGORIES = {
    "price": ("price", "cost", "expensive", "budget", "discount"),
    "timing": ("timing", "later", "next quarter", "busy", "no time"),
    "competitor": ("competitor", "already use", "current vendor", "incumbent"),
    "authority": ("boss", "manager", "approval", "decision maker", "sign-off"),
    "need": ("don't need", "do not need", "not a priority", "works fine"),
}

def classify_note(text):
    low = text.lower()
    return sorted({cat for cat, keys in CATEGORIES.items() if any(k in low for k in keys)})

def count_objections(notes):
    counts = Counter()
    per_note = []
    for note in notes:
        cats = classify_note(note)
        counts.update(cats); per_note.append(cats)
    return {"counts": dict(sorted(counts.items())), "per_note": per_note,
            "total_notes": len(notes), "notes_with_objections": sum(1 for c in per_note if c)}

def top_category(notes):
    counts = count_objections(notes)["counts"]
    if not counts: return None
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
