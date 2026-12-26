import time
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from .db import get_db
from .models import User, Conversation, Message, UsageEvent, now, uid
from .schemas import Ask, Feedback
from .security import current_user, rate_limit, audit
from .providers import provider
from .config import settings
from .metrics import record_provider
from .rag import citations_accessible, ABSTAIN
from .rag_service import run_rag

router=APIRouter(tags=['chat'])


def owned(db,user,conversation_id):
    convo=db.scalar(select(Conversation).where(Conversation.id==conversation_id,Conversation.organization_id==user.organization_id,Conversation.user_id==user.id))
    if not convo: raise HTTPException(404,'Conversation not found')
    return convo


def message_json(db,user,message):
    refs=[{'id':i} for i in message.context_source_ids]+message.citations
    # Legacy generated messages have no complete context manifest; fail closed.
    visible=not (message.citations and not message.context_source_ids) and citations_accessible(db,user,refs)
    return {'id':message.id,'role':message.role,'content':message.content if visible else 'This answer is no longer accessible because its sources have changed.', 'citations':message.citations if visible else [],'feedback':message.feedback,'created_at':message.created_at}


@router.get('/conversations')
def conversations(offset: int=Query(0,ge=0),limit: int=Query(100,ge=1,le=100),user: User=Depends(current_user),db: Session=Depends(get_db)):
    rows=db.scalars(select(Conversation).where(Conversation.organization_id==user.organization_id,Conversation.user_id==user.id).order_by(Conversation.created_at.desc(),Conversation.id).offset(offset).limit(limit))
    return [{'id':row.id,'title':row.title,'created_at':row.created_at} for row in rows]


@router.get('/conversations/{conversation_id}')
def history(conversation_id: str,offset: int=Query(0,ge=0),limit: int=Query(100,ge=1,le=100),user: User=Depends(current_user),db: Session=Depends(get_db)):
    convo=owned(db,user,conversation_id)
    rows=db.scalars(select(Message).where(Message.conversation_id==convo.id).order_by(Message.created_at,Message.id).offset(offset).limit(limit))
    return {'id':convo.id,'title':convo.title,'messages':[message_json(db,user,row) for row in rows]}


@router.delete('/conversations/{conversation_id}',status_code=204)
def clear(conversation_id: str,user: User=Depends(current_user),db: Session=Depends(get_db)):
    convo=owned(db,user,conversation_id); audit(db,user,'conversation.delete',convo.id); db.delete(convo); db.commit(); return Response(status_code=204)


@router.post('/chat')
def ask(body: Ask,user: User=Depends(current_user),db: Session=Depends(get_db)):
    rate_limit('chat:'+user.id,15)
    rate_limit('chat-org:'+user.organization_id,settings().organization_chat_limit)
    convo=owned(db,user,body.conversation_id) if body.conversation_id else None
    start=time.perf_counter(); retrieval_ms=0.; generation_ms=0.; events=[]; config=settings(); request_id=uid()
    db.commit()  # Release a read-only transaction before network calls.
    answer,citations=ABSTAIN,[]
    try:
        result=run_rag(db,user,body.question,provider_factory=provider)
        events=result.events; retrieval_ms=result.retrieval_ms; generation_ms=result.generation_ms
        if result.error=='rate_limit': raise HTTPException(503,'AI provider is rate limited; retry shortly',headers={'Retry-After':'30'})
        if result.error: raise HTTPException(503,'AI provider or retrieval temporarily unavailable; retry later')
        answer,citations=result.answer,result.citations
        db.refresh(user,with_for_update={'read':True})
        if not user.active: raise HTTPException(401,'Session no longer active')
        # Re-check the complete supplied context, not only the sources the model cited.
        if not citations_accessible(db,user,result.selected,lock=True): answer,citations=ABSTAIN,[]
        if convo: convo=owned(db,user,convo.id)
        else:
            convo=Conversation(organization_id=user.organization_id,user_id=user.id,title=body.question[:100]); db.add(convo); db.flush()
        db.add(Message(conversation_id=convo.id,role='user',content=body.question,citations=[],created_at=now()))
        response=Message(conversation_id=convo.id,role='assistant',content=answer,citations=citations,context_source_ids=[s['id'] for s in result.selected] if citations else [],created_at=now()); db.add(response)
        for kind,result,model,success in events: record_provider(db,user,kind,result,model,success,request_id)
        db.add(UsageEvent(organization_id=user.organization_id,user_id=user.id,kind='question',model=config.chat_model,request_id=request_id,success=True,latency_ms=(time.perf_counter()-start)*1000,retrieval_ms=retrieval_ms,generation_ms=generation_ms))
        db.flush()
        payload={'conversation_id':convo.id,'message':message_json(db,user,response)}
        db.commit()
        return payload
    except Exception as exc:
        db.rollback()
        for kind,result,model,success in events: record_provider(db,user,kind,result,model,success,request_id)
        db.add(UsageEvent(organization_id=user.organization_id,user_id=user.id,kind='question',model=config.chat_model,request_id=request_id,success=False,latency_ms=(time.perf_counter()-start)*1000,retrieval_ms=retrieval_ms,generation_ms=generation_ms))
        db.commit()
        if isinstance(exc,HTTPException): raise exc
        raise HTTPException(503,'Unable to answer right now. Check AI provider configuration or retry later.')


@router.post('/messages/{message_id}/feedback')
def feedback(message_id: str,body: Feedback,user: User=Depends(current_user),db: Session=Depends(get_db)):
    row=db.scalar(select(Message).join(Conversation,Message.conversation_id==Conversation.id).where(Message.id==message_id,Message.role=='assistant',Conversation.organization_id==user.organization_id,Conversation.user_id==user.id))
    if not row: raise HTTPException(404,'Message not found')
    row.feedback=body.helpful; db.commit(); return {'feedback':row.feedback}
