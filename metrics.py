import json
import re
from typing import Any

ARC_LABELS = {
    'Rags to Riches',
    'Riches to Rags',
    'Man in Hole',
    'Icarus',
    'Double Man in Hole',
    'Cinderella',
    'Oedipus',
}

TP_ALIASES = {
    'tp1': ['tp1', 'opportunity'],
    'tp2': ['tp2', 'change of plans', 'change_of_plans', 'changeofplans'],
    'tp3': ['tp3', 'point of no return', 'point_of_no_return', 'pointofnoreturn'],
    'tp4': ['tp4', 'major setback', 'major_setback', 'majorsetback'],
    'tp5': ['tp5', 'climax'],
}


def _normalize_key(key: str) -> str:
    return key.strip().lower().replace('-', ' ').replace('_', ' ')


def extract_json_block(text: str) -> Any | None:
    text = text.strip()
    fence_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        try:
            return json.loads(fence_match.group(1))
        except json.JSONDecodeError:
            pass
    brace_match = re.search(r'(\{.*\})', text, flags=re.DOTALL)
    if brace_match:
        candidate = brace_match.group(1)
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            candidate = candidate.replace("'", '"')
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                return None
    return None


def parse_tp_prediction(text: str) -> dict | None:
    obj = extract_json_block(text)
    if isinstance(obj, dict):
        out = {}
        for canonical, aliases in TP_ALIASES.items():
            found = None
            for key, value in obj.items():
                key_norm = _normalize_key(str(key))
                if key_norm in aliases:
                    found = value
                    break
            if found is None:
                return None
            try:
                out[canonical] = int(found)
            except Exception:
                return None
        if list(out.values()) != sorted(out.values()):
            return None
        return out

    numbers = re.findall(r'"?(?:tp[1-5]|Opportunity|Change of Plans|Point of No Return|Major Setback|Climax)"?\s*[:=]\s*(\d+)', text, flags=re.IGNORECASE)
    if len(numbers) >= 5:
        vals = [int(x) for x in numbers[:5]]
        if vals == sorted(vals):
            return {'tp1': vals[0], 'tp2': vals[1], 'tp3': vals[2], 'tp4': vals[3], 'tp5': vals[4]}
    return None


def parse_arc_prediction(text: str) -> str | None:
    obj = extract_json_block(text)
    if isinstance(obj, dict):
        arc = obj.get('arc') or obj.get('story_arc') or obj.get('label')
        if isinstance(arc, str):
            arc = arc.strip()
            if arc in ARC_LABELS:
                return arc
    for label in ARC_LABELS:
        if label.lower() in text.lower():
            return label
    return None


def tp_exact_metrics(records: list[dict]) -> dict:
    keys = ['tp1', 'tp2', 'tp3', 'tp4', 'tp5']
    result = {}
    for key in keys:
        valid = [r for r in records if r.get('pred') and r.get('gold')]
        result[f'{key}_exact'] = sum(int(r['pred'][key] == r['gold'][key]) for r in valid) / len(valid) if valid else None
        result[f'{key}_fuzzy_pm3'] = sum(int(abs(r['pred'][key] - r['gold'][key]) <= 3) for r in valid) / len(valid) if valid else None
    exact_vals = [result[f'{k}_exact'] for k in keys if result[f'{k}_exact'] is not None]
    fuzzy_vals = [result[f'{k}_fuzzy_pm3'] for k in keys if result[f'{k}_fuzzy_pm3'] is not None]
    result['macro_exact'] = sum(exact_vals) / len(exact_vals) if exact_vals else None
    result['macro_fuzzy_pm3'] = sum(fuzzy_vals) / len(fuzzy_vals) if fuzzy_vals else None
    result['n_scored'] = len([r for r in records if r.get('pred') and r.get('gold')])
    result['n_total'] = len(records)
    result['parse_rate'] = result['n_scored'] / result['n_total'] if result['n_total'] else None
    return result


def arc_accuracy(records: list[dict]) -> dict:
    valid = [r for r in records if r.get('pred') and r.get('gold')]
    accuracy = sum(int(r['pred'] == r['gold']) for r in valid) / len(valid) if valid else None
    return {
        'accuracy': accuracy,
        'n_scored': len(valid),
        'n_total': len(records),
        'parse_rate': len(valid) / len(records) if records else None,
    }
