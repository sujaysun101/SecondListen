"""Transcript metrics that coach, not surveil. Every score shows its evidence."""
import re
def analyze(turns):
    # turns: list of (speaker, text); speaker is rep or prospect
    rep=[t for s,t in turns if s=="rep"]; pro=[t for s,t in turns if s=="prospect"]
    rw=sum(len(t.split()) for t in rep); pw=sum(len(t.split()) for t in pro)
    questions=sum(t.count("?") for t in rep)
    next_steps=any(re.search(r"next step|send (you|over)|book|schedule|follow up",t,re.I) for t in rep)
    return {"rep_talk_ratio":round(rw/(rw+pw),3) if rw+pw else 0,
            "rep_questions":questions,"next_steps_agreed":next_steps,
            "longest_rep_monologue_words":max((len(t.split()) for t in rep),default=0)}
def coach_notes(m):
    notes=[]
    if m["rep_talk_ratio"]>0.65: notes.append("Rep talked over 65 percent. Ask one more discovery question before pitching.")
    if m["rep_questions"]<3: notes.append("Fewer than 3 rep questions. Discovery is thin.")
    if not m["next_steps_agreed"]: notes.append("No next step detected. End with a dated next step.")
    return notes or ["Balanced call. Keep the same structure."]
