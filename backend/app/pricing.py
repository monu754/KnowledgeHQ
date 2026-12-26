import json
import math


def estimate_cost(model: str, input_tokens: int, output_tokens: int, pricing_json: str):
    """USD; model-keyed per-million-token input/output rates. Missing = unknown."""
    try:
        price = json.loads(pricing_json)[model]
        a, b = float(price['input']), float(price['output'])
        if not all(math.isfinite(x) and x >= 0 for x in (a,b)) or min(input_tokens,output_tokens)<0:
            return None
        return (a*input_tokens+b*output_tokens)/1_000_000
    except (ValueError, KeyError, TypeError):
        return None
