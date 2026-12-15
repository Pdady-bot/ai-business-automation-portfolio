import json
import re
from storage import DATA
from assistant_tools import compose

POLICIES = {code: (title, body) for code, title, body in json.loads((DATA/"policies.json").read_text(encoding="utf-8-sig"))}
# Only answer covered intents. Exceptions, order lookups and ambiguous requests go to staff.
PATTERNS = {"RET-01": r"\breturn(?:s|ing)?\b", "SHIP-02": r"\b(delivery|shipping|ship|tracking)\b",
            "REF-03": r"\brefunds?\b", "DMG-04": r"\b(damaged|broken|damage)\b"}

def answer(question):
    q = question.casefold()
    if re.search(r"\b(custom|personalized|used|worn|late|international|exception|cancel|exchange|missing|lost|stolen|where is|my refund|fee|cost|free|gift|sale|warranty|already|yesterday)\b|\d+", q):
        return None
    matches = [code for code, pattern in PATTERNS.items() if re.search(pattern, q)]
    if len(matches) == 1:
        code = matches[0]
        return code, *POLICIES[code]
    return None

def handoff(db, key, question, use_ai=False):
    summary = question.strip()
    if use_ai:
        summary = compose("Summarize this customer request for a human agent. Preserve uncertainties. Never approve an exception.", question)
    with db:
        db.execute("INSERT OR IGNORE INTO tickets(request_key,question,summary) VALUES(?,?,?)", (key,question,summary))
    return db.execute("SELECT id FROM tickets WHERE request_key=?", (key,)).fetchone()[0]

