"""Transactional content revocation before deleting or replacing chunks."""
from sqlalchemy import text

REDACTED='This answer is no longer accessible because its sources have changed.'


def scrub_dependent_answers(db,document):
    # In the same transaction, remove derived answer text and copied excerpts from
    # assistant messages referencing this document, including uncited context.
    # User-authored questions and backup retention have separate policies.
    db.execute(text("""
        UPDATE messages AS m SET content=:redacted, citations='[]'::json, context_source_ids='[]'::json
        FROM conversations AS cv
        WHERE cv.id=m.conversation_id AND cv.organization_id=:organization_id AND m.role='assistant'
          AND (EXISTS (SELECT 1 FROM json_array_elements(m.citations) AS cited(item) WHERE cited.item->>'document_id'=:document_id)
            OR EXISTS (SELECT 1 FROM json_array_elements_text(m.context_source_ids) AS ctx(chunk_id)
                        JOIN chunks AS ch ON ch.id=ctx.chunk_id AND ch.organization_id=cv.organization_id
                        WHERE ch.document_id=:document_id))
    """),{'redacted':REDACTED,'organization_id':document.organization_id,'document_id':document.id})
