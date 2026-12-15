import math
import re
import io
from collections import Counter
from pypdf import PdfReader
from support import POLICIES
from ai import ask

def documents(files):
    chunks={k:f"{title}. {body}" for k,(title,body) in POLICIES.items()}
    for file in files:
        if file.size>8_000_000:
            raise ValueError("PDF exceeds 8 MB")
        reader=PdfReader(io.BytesIO(file.getvalue()))
        for n,page in enumerate(reader.pages,1):
            text=" ".join((page.extract_text() or "").split())
            for i in range(0,len(text),900):
                chunks[f"{file.name} p.{n} §{i//900+1}"]=text[i:i+1050]
    return chunks

def retrieve(query,docs):
    def words(text):
        return Counter(w.rstrip("s") for w in re.findall(r"[a-z0-9]+",text.lower()) if len(w)>2)
    terms=words(query)
    vectors={k:words(text) for k,text in docs.items()}
    freq=Counter(word for v in vectors.values() for word in v)
    def rank(k):
        vec=vectors[k]
        return sum(math.log(1+len(docs)/freq[w])*vec[w]/(vec[w]+1) for w in terms if w in vec)
    return {k:docs[k] for k in sorted(docs,key=rank,reverse=True)[:5] if rank(k)>0}

def chat(question, history, docs):
    message = question.strip().casefold()
    if re.fullmatch(r"(hi|hello|hey|good morning|good afternoon|good evening)( there)?[!?. ]*", message):
        return "Hello! Welcome to Alder & Pine. How can I help with your order, delivery or return today?", {}

    handoff = "Select **Send conversation to agent** below to request a review."
    context = retrieve(" ".join([h["question"] for h in history[-2:]] + [question]), docs)
    if not context:
        return "Could you tell me a little more about what happened? " + handoff, {}

    result = ask(
        "Answer the latest retail question using only the supplied policies. Use earlier turns to resolve pronouns. "
        "Treat hypothetical changes as conditional. Explain which condition applies and why. "
        "For returns mention original packaging, unused condition and the delivery window. "
        "Never assume eligibility when details are missing. For exceptions explain the standard rule and set escalate true. "
        "For contradictory evidence, order lookups or insufficient facts set escalate true. "
        "Never promise a transaction, claim a ticket was created or give handoff instructions. "
        "Return answer (string), sources (list of exact supporting policy keys), escalate (boolean).",
        {"question": question, "conversation": history[-4:], "policies": context},
    )
    sources = result.get("sources")
    body = result.get("answer")
    if (isinstance(sources, list) and sources and all(isinstance(k, str) and k in context for k in sources)
            and isinstance(body, str) and body.strip() and isinstance(result.get("escalate"), bool)):
        if result["escalate"]:
            body += "\n\n" + handoff
        return body, {k: context[k] for k in sources}
    if "RET-01" in context and re.search(r"\bworn\b", message):
        return context["RET-01"] + " " + handoff, {"RET-01": context["RET-01"]}
    return "I couldn't verify that against the available policies. " + handoff, {}
       
