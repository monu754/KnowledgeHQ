"""Operator-only live evaluator; refuses non-synthetic or incomplete corpora."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from .evaluation_metrics import validate_dataset, score_case, summarize


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',type=Path,required=True)
    parser.add_argument('--user-email',required=True)
    parser.add_argument('--output',type=Path,default=Path('rag-evaluation-report.json'))
    parser.add_argument('--allow-provider-cost',action='store_true',help='Explicitly permit live embedding/generation/verification API calls')
    args=parser.parse_args()
    if not args.allow_provider_cost: parser.error('Live evaluation may incur API charges; pass --allow-provider-cost explicitly.')
    from sqlalchemy import select
    from .db import SessionLocal
    from .models import User,Document,UsageEvent,uid
    from .security import document_filter
    from .config import settings
    from .rag_service import run_rag
    from .metrics import record_provider
    from .pricing import estimate_cost
    import time
    dataset=json.loads(args.dataset.read_text(encoding='utf-8'));cases=validate_dataset(dataset); config=settings()
    corpus={name:hashlib.sha256((args.dataset.parent/name).read_bytes()).hexdigest() for name in dataset['corpus']}
    rows=[]
    with SessionLocal() as db:
        user=db.scalar(select(User).where(User.email==args.user_email.lower(),User.active==True,User.role=='admin'))
        if not user: raise SystemExit('Use an active administrator of a dedicated synthetic evaluation organization')
        docs=list(db.scalars(select(Document).where(document_filter(user))))
        if len(docs)!=len(corpus) or {d.name:d.checksum for d in docs}!=corpus or any(d.status!='indexed' for d in docs):
            raise SystemExit('Refusing evaluation: authorized knowledge base must exactly match the indexed synthetic fixture files')
        db.commit()
        for case in cases:
            begin=time.perf_counter(); result=run_rag(db,user,case['question'])
            if result.error: db.rollback()
            request_id=uid()
            costs=[]
            for kind,event,model,success in result.events:
                record_provider(db,user,kind,event,model,success,request_id=request_id)
                costs.append(estimate_cost(event.model,event.input_tokens,event.output_tokens,config.model_pricing_json) if event else None)
            db.add(UsageEvent(organization_id=user.organization_id,user_id=user.id,kind='evaluation',model=config.chat_model,request_id=request_id,success=not result.error,latency_ms=(time.perf_counter()-begin)*1000,retrieval_ms=result.retrieval_ms,generation_ms=result.generation_ms))
            db.commit()
            row=score_case(case,result.answer,result.citations,result.baseline,result.selected,result.error)
            row.update(abstention_reason=result.abstention_reason,baseline_sources=[{'document':c['document_name'],'locator':c['locator']} for c in result.baseline],selected_sources=[{'document':c['document_name'],'locator':c['locator']} for c in result.selected],retrieval_ms=result.retrieval_ms,generation_ms=result.generation_ms,provider_models=[event.model for _,event,_,_ in result.events if event],input_tokens=sum(event.input_tokens for _,event,_,_ in result.events if event),output_tokens=sum(event.output_tokens for _,event,_,_ in result.events if event),estimated_cost_usd=sum(cost for cost in costs if cost is not None) if costs and all(cost is not None for cost in costs) else None)
            rows.append(row)
            # Persist intermediate progress and aggregate metrics even if interrupted.
            report={'dataset_version':dataset['version'],'dataset_sha256':hashlib.sha256(args.dataset.read_bytes()).hexdigest(),'created_at':datetime.now(timezone.utc).isoformat(),'configured_models':{'embedding':config.embedding_model,'generation':config.chat_model,'verifier':config.verifier_model or config.chat_model},'settings':{'top_k':config.top_k,'candidates':config.retrieval_candidates,'threshold':config.retrieval_threshold,'rerank':config.rerank_enabled,'context_chars':config.max_context_chars,'verify':config.verify_claims},'summary':summarize(rows),'cases':rows}
            report['summary']['planned_cases']=len(cases)
            report['summary']['not_run_cases']=len(cases)-len(rows)
            args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
            print(f'{case["id"]} {case["category"]}: '+('ERROR' if result.error else f'proxy={row["answer_proxy"]}'))
            if len(rows)>=3 and all(previous['error'] for previous in rows[-3:]):
                print('Stopped after three consecutive failed cases; remaining cases are not run.');break
    print(json.dumps(report['summary'],indent=2))
    if report['summary']['failed_cases'] or report['summary']['not_run_cases']: raise SystemExit(2)


if __name__=='__main__': main()
