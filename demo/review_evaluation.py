"""Apply reviewer judgments to a completed synthetic evaluation report.

Review JSON is an object mapping Q01...Q50 to {correct: true|false,
citation_correct: true|false, notes: string}. Reviewers must inspect answers
against the reference answer and actual source passages, including qualifiers.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app.evaluation_metrics import summarize

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path); parser.add_argument('review',type=Path); parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); report=json.loads(args.report.read_text(encoding='utf-8')); review=json.loads(args.review.read_text(encoding='utf-8'))
    if len(report['cases'])!=50 or any(row['error'] for row in report['cases']): raise SystemExit('Complete a successful 50-case evaluation before final review')
    if set(review)!={row['id'] for row in report['cases'] if not row['error']}: raise SystemExit('Review must cover exactly all successful cases')
    for row in report['cases']:
        if row['error']: continue
        judgment=review[row['id']]
        if type(judgment.get('correct')) is not bool or type(judgment.get('citation_correct')) is not bool or not isinstance(judgment.get('notes'),str): raise SystemExit('Each judgment requires two literal booleans and notes')
        row.update(human_correct=judgment['correct'],human_citation_correct=judgment['citation_correct'],human_notes=judgment['notes'])
    report['summary']=summarize(report['cases']);args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps(report['summary'],indent=2))

if __name__=='__main__': main()
