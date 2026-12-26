"""Offline gold-evidence scoring; never equate lexical checks with human accuracy."""
from collections import Counter
import re
from .grounding import ABSTAIN, normalized_quote

CATEGORIES={'direct':20,'multi_document':10,'reasoning':10,'unanswerable':10}


def matches(chunk,gold):
    return chunk.get('document_name')==gold['document'] and normalized_quote(gold['anchor']).casefold() in normalized_quote(chunk.get('excerpt','')).casefold()


def validate_dataset(dataset):
    cases=dataset['cases']; corpus=dataset['corpus']
    if len(cases)!=50 or Counter(c['category'] for c in cases)!=CATEGORIES: raise ValueError('Wrong evaluation distribution')
    if len({c['id'] for c in cases})!=50 or len({c['question'] for c in cases})!=50: raise ValueError('Duplicate case or question')
    for case in cases:
        gold=case['evidence']; facts=case['required_facts']; unknown=case['category']=='unanswerable'
        if unknown!=(not gold) or unknown!=(not facts): raise ValueError(f'Invalid labels: {case["id"]}')
        if any(g['document'] not in corpus or not g['anchor'].strip() for g in gold): raise ValueError('Invalid source reference')
        if case['category']=='multi_document' and len({g['document'] for g in gold})<2: raise ValueError('Multi-document case requires two documents')
        for group in facts:
            if not group: raise ValueError('Empty fact group')
            for pattern in group: re.compile(pattern,re.I)
    return cases


def rank_metrics(chunks,gold):
    if not gold: return {'recall':None,'precision':None,'mrr':None,'all_evidence':None}
    hits=[any(matches(c,g) for g in gold) for c in chunks]
    recall=sum(any(matches(c,g) for c in chunks) for g in gold)/len(gold)
    return {'recall':recall,'precision':sum(hits)/max(1,len(chunks)),'mrr':next((1/(i+1) for i,v in enumerate(hits) if v),0.),'all_evidence':recall==1.}


def score_case(case,answer,citations,baseline,selected,error=None):
    gold=case['evidence']; unknown=not gold
    report={'id':case['id'],'category':case['category'],'question':case['question'],'reference_answer':case['reference_answer'],'error':error,'answer':answer,'citations':citations,'baseline':rank_metrics(baseline,gold),'reranked':rank_metrics(selected,gold),'human_correct':None,'human_citation_correct':None}
    if error:
        report.update(abstained=None,answer_proxy=None,citation_precision=None,citation_recall=None,quote_provenance=None,unsupported_answer=None);return report
    abstained=answer==ABSTAIN and not citations
    fact_matches=[any(re.search(pattern,answer,re.I) for pattern in group) for group in case['required_facts']]
    quote_provenance=bool(citations) and all(c.get('supporting_quotes') and all(normalized_quote(q) in normalized_quote(c['excerpt']) for q in c['supporting_quotes']) for c in citations)
    citation=rank_metrics(citations,gold)
    report.update(abstained=abstained,answer_proxy=abstained if unknown else (not abstained and all(fact_matches)),citation_precision=citation['precision'],citation_recall=citation['recall'],quote_provenance=None if abstained else quote_provenance,unsupported_answer=(not abstained) if unknown else False)
    return report


def summarize(rows):
    successful=[r for r in rows if not r['error']]
    def mean(values):
        values=[v for v in values if v is not None]
        return sum(values)/len(values) if values else None
    def metrics(records):
        answered=[r for r in records if r['category']!='unanswerable']; unknown=[r for r in records if r['category']=='unanswerable']
        return {'count':len(records),'vector_recall_at_k':mean([r['baseline']['recall'] for r in answered]),'reranked_recall_at_k':mean([r['reranked']['recall'] for r in answered]),'vector_precision_at_k':mean([r['baseline']['precision'] for r in answered]),'reranked_precision_at_k':mean([r['reranked']['precision'] for r in answered]),'vector_mrr':mean([r['baseline']['mrr'] for r in answered]),'reranked_mrr':mean([r['reranked']['mrr'] for r in answered]),'all_gold_evidence_rate':mean([r['reranked']['all_evidence'] for r in answered]),'answer_correctness_proxy':mean([r['answer_proxy'] for r in records]),'gold_citation_precision':mean([r['citation_precision'] for r in answered]),'gold_citation_recall':mean([r['citation_recall'] for r in answered]),'quote_provenance_rate':mean([r['quote_provenance'] for r in records]),'unsupported_answer_rate':mean([r['unsupported_answer'] for r in unknown]),'false_abstention_rate':mean([r['abstained'] for r in answered]),'human_correctness':mean([r['human_correct'] for r in records]),'human_citation_correctness':mean([r['human_citation_correct'] for r in records]),'human_reviewed':sum(r['human_correct'] is not None and r['human_citation_correct'] is not None for r in records)}
    return {'planned_cases':len(rows),'successful_cases':len(successful),'failed_cases':len(rows)-len(successful),'overall':metrics(successful),'by_category':{category:metrics([r for r in successful if r['category']==category]) for category in CATEGORIES}}
