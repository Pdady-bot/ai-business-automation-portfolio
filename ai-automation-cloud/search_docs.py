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

def chat(question,history,docs):
    context=retrieve(" ".join([h["question"] for h in history[-2:]]+[question]),docs)
    if context:
        result=ask("Answer the latest retail question using only the supplied policies. Handle follow-ups. For exceptions, contradictory evidence, order lookups or insufficient facts set escalate true. Return answer (string), sources (list of exact policy keys), escalate (boolean). Never authorize or promise a transaction.",
                   {"question":question,"conversation":history[-4:],"policies":context})
        sources=result.get("sources",[])
        if result.get("escalate") is False and isinstance(sources,list) and sources and all(k in context for k in sources) and isinstance(result.get("answer"),str):
            return result["answer"],{k:context[k] for k in sources}
    return "An agent needs to review this request. You can open a ticket below.",{}

