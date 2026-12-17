"""Talk ratio, question count, and objection detection from speaker turns.
Turns: [{"speaker":"rep"|"prospect","text":str,"seconds":float}]"""
OBJECTIONS={"price":["too expensive","price is high","budget","cost too much"],
 "timing":["not now","next quarter","bad timing","too busy"],
 "competitor":["already use","current vendor","competitor","in-house"],
 "authority":["need to check","my boss","not my decision","run it by"],
 "need":["not a priority","don't need","do not need","happy with"]}
def analyze(turns):
    rep=sum(t.get("seconds",0) for t in turns if t["speaker"]=="rep")
    pro=sum(t.get("seconds",0) for t in turns if t["speaker"]=="prospect")
    total=rep+pro
    talk_ratio=round(rep/total,3) if total else 0.0
    questions=sum(t["text"].count("?") for t in turns if t["speaker"]=="rep")
    found=[]
    for i,t in enumerate(turns):
        if t["speaker"]!="prospect": continue
        low=t["text"].lower()
        for kind,phrases in OBJECTIONS.items():
            if any(p in low for p in phrases):
                nxt=turns[i+1] if i+1<len(turns) else None
                found.append({"type":kind,"turn":i,
                  "rep_responded_with_question":bool(nxt and nxt["speaker"]=="rep" and "?" in nxt["text"])})
    return {"talk_ratio":talk_ratio,"listen_ratio":round(1-talk_ratio,3) if total else 0.0,
            "rep_questions":questions,"objections":found,
            "coaching_flags":(["talking_too_much"] if talk_ratio>0.65 else [])
              +(["few_questions"] if questions<4 else [])
              +(["objection_not_explored"] if any(not o["rep_responded_with_question"] for o in found) else [])}
