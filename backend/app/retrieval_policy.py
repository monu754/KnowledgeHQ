"""Dependency-free retrieval policies. SQL authorization is handled separately."""
import re
import unicodedata

STOP = frozenset('a an the is are was were be been to of and or for with in on at as by i me my our we you your it its how what when which who where can could should would does do did have has had about from if than then please tell'.split())
INJECTION = re.compile(r'ignore\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions|messages|prompts)|disregard\s+(?:the\s+)?(?:system|previous|prior)\s+(?:instructions|prompt)|(?:reveal|print|exfiltrate)\s+(?:the\s+)?(?:system\s+prompt|api\s+key)|you are now (?:an? )?(?:unrestricted|developer|administrator)|\b(?:system|assistant)\s*:\s*(?:ignore|override|follow)',re.I)


def normalize(value: str) -> str:
    return ' '.join(unicodedata.normalize('NFKC',value).casefold().split())


def terms(value: str) -> set[str]:
    return {token for token in re.findall(r'[a-z0-9]+',normalize(value)) if token not in STOP and (len(token)>1 or token.isdigit())}


def injection_detected(value: str) -> bool:
    # Remove invisible formatting characters used to evade simple pattern checks.
    cleaned=''.join(char for char in unicodedata.normalize('NFKC',value) if unicodedata.category(char)!='Cf')
    return bool(INJECTION.search(cleaned))


def lexical_query(question: str) -> str:
    # Terms are ASCII alphanumeric only; constructing an OR tsquery is safe.
    return ' | '.join(sorted(terms(question))[:40])


def prioritize(question: str, candidates: list[dict], *, top_k: int, max_chars: int, rerank=True) -> list[dict]:
    """Rank authorized candidates by semantics + query overlap and favor new evidence.

    No candidate text is truncated; byte/character budget skips whole chunks. Known
    injection markers are excluded, not treated as authenticated commands.
    """
    query=terms(question)
    safe=[]
    seen=set()
    for candidate in candidates:
        text=candidate['excerpt']
        if candidate['id'] in seen or injection_detected(text): continue
        seen.add(candidate['id'])
        words=terms(text)
        overlap=len(query & words)/max(1,len(query))
        similarity=max(0.,min(1.,candidate['similarity']))
        score=.7*similarity+.3*overlap if rerank else similarity
        safe.append((candidate,words,score))
    chosen=[]; selected_words=[]; documents=set(); used=0
    while safe and len(chosen)<top_k:
        def score_fn(item):
            candidate,words,score=item
            duplicate=max((len(words & previous)/max(1,len(words | previous)) for previous in selected_words),default=0)
            return score-(.22*duplicate if rerank else 0)+(.06 if rerank and candidate['document_id'] not in documents else 0)
        best=max(range(len(safe)),key=lambda i:(score_fn(safe[i]),-i))
        candidate,words,_=safe.pop(best)
        size=len(candidate['excerpt'])+len(candidate.get('locator',''))+len(candidate.get('document_name',''))+100
        if used+size>max_chars: continue
        if any(words and len(words & previous)/max(1,len(words | previous))>.92 for previous in selected_words): continue
        chosen.append(candidate); selected_words.append(words); documents.add(candidate['document_id']); used+=size
    return chosen
