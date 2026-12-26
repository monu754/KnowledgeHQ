from sqlalchemy import select, func, literal_column, text
from .config import settings
from .models import Chunk, Document
from .security import document_filter

from .grounding import ABSTAIN, validated_answer
from .retrieval_policy import lexical_query, prioritize


def retrieve_candidates(db,user,embedding,question,embedding_model=None):
    config=settings()
    distance=Chunk.embedding.cosine_distance(embedding)
    eligible=(select(Chunk,Document,distance.label('distance'))
        .join(Document,(Chunk.document_id==Document.id)&(Chunk.organization_id==Document.organization_id))
        .where(document_filter(user),Document.status=='indexed',Chunk.organization_id==user.organization_id,
               Chunk.embedding_model==(embedding_model or config.embedding_model)))
    semantic=eligible.where(distance<=1-config.retrieval_threshold)
    limit=config.retrieval_candidates
    # Adding zero to the order expression prevents approximate index use in exact mode.
    exact=semantic.order_by(distance+0,Chunk.id).limit(limit)
    if config.retrieval_mode=='hnsw':
        # pgvector >=0.8 supports bounded iterative scans under selective ACL filters.
        db.execute(text("SET LOCAL hnsw.iterative_scan = 'strict_order'"))
        db.execute(text('SET LOCAL hnsw.ef_search = 100'))
        rows=list(db.execute(semantic.order_by(distance).limit(limit)))
        if len(rows)<min(config.top_k,limit): rows=list(db.execute(exact))
    else: rows=list(db.execute(exact))
    def serialize(records):
        return [{'id':chunk.id,'document_id':doc.id,'document_name':doc.name,'locator':chunk.locator,
                 'excerpt':chunk.content,'similarity':round(1-float(score),4)} for chunk,doc,score in records]
    vector=serialize(rows)
    query=lexical_query(question)
    lexical=[]
    if query and config.rerank_enabled:
        language=literal_column("'english'::regconfig")
        ts_vector=func.to_tsvector(language,Chunk.content)
        ts_query=func.to_tsquery(language,query)
        statement=eligible.where(ts_vector.op('@@')(ts_query)).order_by(func.ts_rank_cd(ts_vector,ts_query).desc(),Chunk.id).limit(limit)
        lexical=serialize(db.execute(statement))
    candidates=list({item['id']:item for item in [*vector,*lexical]}.values())
    return vector,candidates


def retrieve(db,user,embedding,question=''):
    config=settings()
    vector,candidates=retrieve_candidates(db,user,embedding,question)
    return prioritize(question,candidates,top_k=config.top_k,max_chars=config.max_context_chars,rerank=config.rerank_enabled)


def citations_accessible(db,user,citations,lock=False):
    if not citations: return True
    ids={citation['id'] for citation in citations}
    statement=select(Chunk.id).join(Document,(Chunk.document_id==Document.id)&(Chunk.organization_id==Document.organization_id)).where(Chunk.id.in_(ids),document_filter(user),Document.status=='indexed',Chunk.organization_id==user.organization_id)
    if lock: statement=statement.with_for_update(read=True,of=(Document,Chunk))
    allowed=set(db.scalars(statement))
    return ids==allowed
