"""Discovery question ratio in call transcripts."""
from dataclasses import dataclass

@dataclass
class Turn:
    speaker: str
    text: str

def is_question(text):
    return text.strip().endswith("?")

def question_ratio(turns, speaker):
    mine = [t for t in turns if t.speaker == speaker]
    if not mine:
        return 0.0
    return round(sum(1 for t in mine if is_question(t.text)) / len(mine), 3)

def question_counts(turns):
    counts = {}
    for t in turns:
        counts.setdefault(t.speaker, {"turns": 0, "questions": 0})
        counts[t.speaker]["turns"] += 1
        if is_question(t.text):
            counts[t.speaker]["questions"] += 1
    return counts

def discovery_score(turns, rep="rep"):
    """Reps asking more discovery questions score higher; capped at 1.0."""
    return min(1.0, round(question_ratio(turns, rep) * 2, 3))
