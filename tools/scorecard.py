
"""Call scorecard from talk ratio and question counts."""
def talk_ratio(rep_words, client_words):
    total=rep_words+client_words
    if total<=0: raise ValueError("no words in call")
    return round(rep_words/total*100,1)
def scorecard(rep_words, client_words, questions, objections):
    ratio=talk_ratio(rep_words, client_words)
    notes=[]
    if ratio>70: notes.append("Rep talked more than 70 percent of the call")
    if questions==0: notes.append("No discovery questions recorded")
    if objections>0: notes.append(f"{objections} objections raised")
    return {"talk_ratio":ratio,"questions":questions,"objections":objections,"notes":notes}
