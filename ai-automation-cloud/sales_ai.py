from ai import ask

def qualify(text):
    info=ask("Extract email, company, need, budget, timing as strings from this agency inquiry. Use empty strings for absent fields. Score fit for a data analytics and automation agency from 0 to 100 as score, with a one-sentence reason grounded in the request. No demographic assumptions.",text)
    fields={k:str(info.get(k) or "").strip() for k in ("email","company","need","budget","timing")}
    return fields,max(0,min(100,int(info["score"]))),str(info["reason"])

