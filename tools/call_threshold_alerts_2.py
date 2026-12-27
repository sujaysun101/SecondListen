"""Flag records crossing a numeric threshold for call records."""
def _num(r, field):
    try: return float(r.get(field, 0) or 0)
    except Exception: return 0.0

def group_counts(records, field="status"):
    out={}
    for r in records or []:
        key=str(r.get(field, "unknown"))
        out[key]=out.get(key,0)+1
    return out

def total(records, field="amount"):
    return round(sum(_num(r, field) for r in records or []), 2)

def summarise(records, group_field="status", value_field="amount"):
    records=records or []
    return {"count": len(records), "total": total(records, value_field), "by_group": group_counts(records, group_field)}

def flag_over(records, field="amount", threshold=0):
    return [r for r in records or [] if _num(r, field) > threshold]

def top(records, field="amount", limit=5):
    return sorted(records or [], key=lambda r: _num(r, field), reverse=True)[:limit]
