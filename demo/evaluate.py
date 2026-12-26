"""Convenience launcher for the operator-only backend evaluator."""
from pathlib import Path
import sys

if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
    if '--dataset' not in sys.argv: sys.argv.extend(['--dataset',str(Path(__file__).with_name('evaluation.json'))])
    from app.evaluate import main
    main()
