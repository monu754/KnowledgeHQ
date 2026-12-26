from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, case
from sqlalchemy.orm import Session
from .db import get_db
from .models import User, Document, UsageEvent
from .security import current_user, document_filter

router=APIRouter(tags=['analytics'])


@router.get('/dashboard')
def dashboard(user: User=Depends(current_user),db: Session=Depends(get_db)):
    documents=dict(db.execute(select(Document.status,func.count()).where(document_filter(user)).group_by(Document.status)).all())
    users=db.scalar(select(func.count()).select_from(User).where(User.organization_id==user.organization_id)) if user.role=='admin' else None
    filters=[UsageEvent.organization_id==user.organization_id,UsageEvent.kind=='question']
    if user.role!='admin': filters.append(UsageEvent.user_id==user.id)
    questions=db.scalar(select(func.count()).select_from(UsageEvent).where(*filters))
    return {'documents':documents,'users':users,'questions':questions}


@router.get('/analytics')
def analytics(days: int=Query(30,ge=1,le=365),user_id: str | None=None,organization_id: str | None=None,start: datetime | None=None,end: datetime | None=None,user: User=Depends(current_user),db: Session=Depends(get_db)):
    if organization_id and organization_id!=user.organization_id: raise HTTPException(403,'Organization unavailable')
    if user_id and user.role!='admin' and user_id!=user.id: raise HTTPException(403,'User analytics unavailable')
    if user_id and not db.scalar(select(User.id).where(User.id==user_id,User.organization_id==user.organization_id)): raise HTTPException(404,'User not found')
    end=end or datetime.now(timezone.utc); start=start or end-timedelta(days=days)
    if start.tzinfo is None or end.tzinfo is None or start>=end or end-start>timedelta(days=366): raise HTTPException(400,'Invalid date range; use timezone-aware dates')
    filters=[UsageEvent.organization_id==user.organization_id,UsageEvent.created_at>=start,UsageEvent.created_at<=end]
    if user.role!='admin': filters.append(UsageEvent.user_id==user.id)
    elif user_id: filters.append(UsageEvent.user_id==user_id)
    qfilters=[*filters,UsageEvent.kind=='question']; pfilters=[*filters,UsageEvent.kind.in_(['embed','generate','verify','ingest'])]
    q=db.execute(select(func.count(),func.sum(case((UsageEvent.success==True,1),else_=0)),func.avg(UsageEvent.latency_ms),func.avg(UsageEvent.retrieval_ms),func.avg(UsageEvent.generation_ms)).where(*qfilters)).one()
    p=db.execute(select(func.coalesce(func.sum(UsageEvent.api_requests),0),func.coalesce(func.sum(UsageEvent.input_tokens),0),func.coalesce(func.sum(UsageEvent.output_tokens),0),func.sum(UsageEvent.estimated_cost),func.count().filter(UsageEvent.estimated_cost.is_(None))).where(*pfilters)).one()
    percentiles={}
    for label,fraction,minimum in [('p50',0.5,2),('p95',0.95,20),('p99',0.99,100)]:
        percentiles[label]=db.scalar(select(func.percentile_cont(fraction).within_group(UsageEvent.latency_ms)).where(*qfilters)) if q[0]>=minimum else None
    processing_filters=[document_filter(user),Document.created_at>=start,Document.created_at<=end]
    if user_id: processing_filters.append(Document.owner_id==user_id)
    processing=db.scalar(select(func.avg(Document.processing_ms)).where(*processing_filters))
    ask_tokens=db.scalar(select(func.coalesce(func.sum(UsageEvent.input_tokens+UsageEvent.output_tokens),0)).where(*pfilters,UsageEvent.kind.in_(['embed','generate','verify'])))
    breakdown=db.execute(select(UsageEvent.user_id,func.sum(UsageEvent.estimated_cost),func.count().filter(UsageEvent.estimated_cost.is_(None))).where(*pfilters).group_by(UsageEvent.user_id)).all()
    by_model=db.execute(select(UsageEvent.model,func.sum(UsageEvent.api_requests),func.sum(UsageEvent.input_tokens),func.sum(UsageEvent.output_tokens),func.sum(UsageEvent.estimated_cost)).where(*pfilters).group_by(UsageEvent.model)).all()
    return {'questions':q[0],'successful_questions':q[1] or 0,'failed_questions':q[0]-(q[1] or 0),'success_rate':(q[1] or 0)/q[0] if q[0] else None,'average_latency_ms':q[2],'retrieval_ms':q[3],'generation_ms':q[4],**percentiles,'processing_ms':processing,'api_requests':p[0],'input_tokens':p[1],'output_tokens':p[2],'estimated_cost_usd':p[3],'unpriced_requests':p[4],'average_tokens_per_question':ask_tokens/q[0] if q[0] else None,'cost_by_user':[{'user_id':a,'estimated_cost_usd':b,'unpriced_requests':c} for a,b,c in breakdown],'by_model':[{'model':a,'requests':b,'input_tokens':c,'output_tokens':d,'estimated_cost_usd':e} for a,b,c,d,e in by_model]}
