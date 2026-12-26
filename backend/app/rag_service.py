"""Shared orchestration used by chat and the operator's evaluation runner."""
from dataclasses import dataclass, field
import time
from .config import settings
from .grounding import ABSTAIN, validate_claims, render_claims, verified
from .providers import provider, failure_kind
from .rag import retrieve_candidates
from .retrieval_policy import prioritize


@dataclass
class RAGResult:
    answer: str=ABSTAIN
    citations: list=field(default_factory=list)
    baseline: list=field(default_factory=list)
    selected: list=field(default_factory=list)
    events: list=field(default_factory=list)
    retrieval_ms: float=0.
    generation_ms: float=0.
    error: str | None=None
    abstention_reason: str | None=None


def run_rag(db,user,question,provider_factory=provider):
    config=settings(); out=RAGResult(); start=time.perf_counter(); generation_start=None; ai=None
    def call(kind,model,fn):
        try:
            result=fn(); out.events.append((kind,result,model,True)); return result
        except Exception:
            out.events.append((kind,None,model,False)); raise
    try:
        ai=provider_factory()
        embedding=call('embed',config.embedding_model,lambda:ai.embed([question]))
        db.refresh(user)
        if not user.active: raise RuntimeError('User access changed')
        vector,candidates=retrieve_candidates(db,user,embedding.value[0],question,embedding.model)
        out.baseline=prioritize(question,vector,top_k=config.top_k,max_chars=config.max_context_chars,rerank=False)
        out.selected=prioritize(question,candidates,top_k=config.top_k,max_chars=config.max_context_chars,rerank=config.rerank_enabled)
        db.commit()  # No writes in this stage; return the pooled connection during LLM calls.
        out.retrieval_ms=(time.perf_counter()-start)*1000
        if not out.selected:
            out.abstention_reason='no_candidates';return out
        generation_start=time.perf_counter()
        result=call('generate',config.chat_model,lambda:ai.answer(question,[{'id':s['id'],'locator':s['locator'],'document_name':s['document_name'],'content':s['excerpt']} for s in out.selected]))
        if not isinstance(result.value,dict) or type(result.value.get('supported')) is not bool or not isinstance(result.value.get('claims'),list):
            out.error='invalid_generation_response';return out
        claims=validate_claims(result.value,out.selected)
        if not claims: out.abstention_reason='model_unsupported' if not result.value['supported'] else 'evidence_rejected'
        if claims and config.verify_claims:
            verdict=call('verify',config.verifier_model or config.chat_model,lambda:ai.verify(question,claims))
            value=verdict.value
            if not isinstance(value,dict) or type(value.get('answers_question')) is not bool or not isinstance(value.get('supported_claims'),list) or len(value['supported_claims'])!=len(claims) or any(type(v) is not bool for v in value['supported_claims']):
                out.error='invalid_verifier_response';return out
            if not verified(value,len(claims)): claims=[];out.abstention_reason='verifier_rejected'
        out.answer,out.citations=render_claims(claims,out.selected)
    except Exception as exc:
        out.error=failure_kind(exc)
        # Do not send exception details or partially validated answers to clients.
        out.answer,out.citations=ABSTAIN,[]
    finally:
        if not out.retrieval_ms: out.retrieval_ms=(time.perf_counter()-start)*1000
        if generation_start is not None: out.generation_ms=(time.perf_counter()-generation_start)*1000
        if ai is not None and callable(getattr(ai,'close',None)):
            try: ai.close()
            except Exception: pass
    return out
