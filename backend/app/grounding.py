ABSTAIN = 'I could not find enough information in your authorized knowledge base to answer this question.'


def normalized_quote(text):
    return ' '.join(text.split())


def validate_claims(result,sources):
    """Require exact source quotes for every claim. This is provenance, not entailment."""
    if not isinstance(result,dict) or result.get('supported') is not True: return []
    claims=result.get('claims')
    if not isinstance(claims,list) or not 1<=len(claims)<=12: return []
    allowed={source['id']:source for source in sources}
    validated=[]
    for claim in claims:
        if not isinstance(claim,dict): return []
        statement=claim.get('text'); evidence=claim.get('evidence')
        if not isinstance(statement,str) or not statement.strip() or len(statement)>1000 or not isinstance(evidence,list) or not 1<=len(evidence)<=6: return []
        refs=[]
        for entry in evidence:
            if not isinstance(entry,dict): return []
            source_id=entry.get('source_id'); quote=entry.get('quote')
            if not isinstance(source_id,str) or source_id not in allowed or not isinstance(quote,str): return []
            quote=normalized_quote(quote)
            if not 12<=len(quote)<=1200 or quote not in normalized_quote(allowed[source_id]['excerpt']): return []
            refs.append({'source_id':source_id,'quote':quote})
        validated.append({'text':statement.strip(),'evidence':refs})
    return validated


def render_claims(claims,sources):
    if not claims: return ABSTAIN,[]
    allowed={source['id']:source for source in sources}
    citations={}; lines=[]
    for claim in claims:
        numbers=[]
        for entry in claim['evidence']:
            source_id=entry['source_id']
            if source_id not in citations:
                citations[source_id]={**allowed[source_id],'number':len(citations)+1,'supporting_quotes':[]}
            citation=citations[source_id]
            if entry['quote'] not in citation['supporting_quotes']: citation['supporting_quotes'].append(entry['quote'])
            if citation['number'] not in numbers: numbers.append(citation['number'])
        lines.append(claim['text']+' '+''.join(f'[{number}]' for number in numbers))
    return '\n\n'.join(lines),list(citations.values())


def verified(result,claim_count):
    # The independent verifier must explicitly approve every claim and answer completeness.
    return isinstance(result,dict) and result.get('answers_question') is True and result.get('supported_claims')==[True]*claim_count and all(type(x) is bool for x in result.get('supported_claims',[]))


def validated_answer(result,sources):
    return render_claims(validate_claims(result,sources),sources)
