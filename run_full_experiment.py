import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from api_clients import call_gemini, call_openai, sleep_with_backoff
from metrics import arc_accuracy, parse_arc_prediction, parse_tp_prediction, tp_exact_metrics
from prompts import arc_system_prompt, arc_user_prompt, tp_system_prompt, tp_user_prompt

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA_ROOT = ROOT.parent / 'narrative_discourse_reproduction' / 'data'


def load_dataset(data_root: Path):
    with open(data_root / 'narratives.json') as f:
        narratives = json.load(f)
    with open(data_root / 'ground_truth_tp.json') as f:
        tp_gold = json.load(f)
    with open(data_root / 'ground_truth_arc.json') as f:
        arc_gold = json.load(f)
    return narratives, tp_gold, arc_gold


def iter_items(task: str, narratives: dict, tp_gold: dict, arc_gold: dict):
    if task in {'tp', 'tp_arc_prior'}:
        ids = sorted(tp_gold.keys())
    elif task == 'arc':
        ids = sorted(arc_gold.keys())
    else:
        raise ValueError(f'Unsupported task: {task}')

    for item_id in ids:
        item = narratives[item_id]
        yield {
            'id': item_id,
            'title': item['title'],
            'source': item['source'],
            'sentences': item['synopsis'],
            'gold_tp': tp_gold.get(item_id),
            'gold_arc': arc_gold.get(item_id),
        }


def make_call(provider: str, model: str, system_prompt: str, user_prompt: str, args) -> dict:
    if provider == 'openai':
        return call_openai(
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            reasoning_effort=args.reasoning_effort,
            temperature=args.temperature,
        )
    if provider == 'gemini':
        return call_gemini(
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=args.temperature if args.temperature is not None else 0.0,
            thinking_budget=args.gemini_thinking_budget,
        )
    raise ValueError(f'Unsupported provider: {provider}')


def load_existing_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    done = set()
    with open(path) as f:
        for line in f:
            if line.strip():
                try:
                    row = json.loads(line)
                    if row.get('id') and row.get('response_text') and not row.get('error'):
                        done.add(row['id'])
                except Exception:
                    continue
    return done


def append_jsonl(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'a') as f:
        f.write(json.dumps(payload, ensure_ascii=False) + '\n')


def run_task(args, task: str, narratives: dict, tp_gold: dict, arc_gold: dict) -> Path:
    out_dir = Path(args.output_dir)
    raw_path = out_dir / 'raw' / f'{args.provider}__{args.model}__{task}.jsonl'
    done_ids = load_existing_ids(raw_path) if args.resume else set()

    count = 0
    for item in iter_items(task, narratives, tp_gold, arc_gold):
        if item['id'] in done_ids:
            continue
        if args.limit is not None and count >= args.limit:
            break

        if task == 'tp':
            system_prompt = tp_system_prompt()
            user_prompt = tp_user_prompt(item['title'], item['sentences'])
        elif task == 'tp_arc_prior':
            system_prompt = tp_system_prompt()
            user_prompt = tp_user_prompt(item['title'], item['sentences'], arc_label=item['gold_arc'])
        elif task == 'arc':
            system_prompt = arc_system_prompt()
            user_prompt = arc_user_prompt(item['title'], item['sentences'])
        else:
            raise ValueError(task)

        response_payload = None
        error_text = None
        for attempt in range(1, args.max_retries + 1):
            try:
                response_payload = make_call(args.provider, args.model, system_prompt, user_prompt, args)
                break
            except Exception as exc:
                error_text = f'{type(exc).__name__}: {exc}'
                if attempt == args.max_retries:
                    break
                sleep_with_backoff(attempt)

        record = {
            'timestamp_utc': datetime.now(timezone.utc).isoformat(),
            'provider': args.provider,
            'model': args.model,
            'task': task,
            'id': item['id'],
            'title': item['title'],
            'source': item['source'],
            'n_sentences': len(item['sentences']),
            'gold_tp': item['gold_tp'],
            'gold_arc': item['gold_arc'],
            'response_text': response_payload['text'] if response_payload else None,
            'usage': response_payload['usage'] if response_payload else None,
            'response_id': response_payload['response_id'] if response_payload else None,
            'error': error_text,
        }
        append_jsonl(raw_path, record)
        count += 1
        if args.sleep_seconds > 0:
            import time
            time.sleep(args.sleep_seconds)

    return raw_path


def score_raw_file(path: Path) -> dict:
    task_records = []
    with open(path) as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get('error') or not row.get('response_text'):
                continue
            if row['task'] in {'tp', 'tp_arc_prior'}:
                pred = parse_tp_prediction(row.get('response_text') or '')
                task_records.append({
                    'source': row['source'],
                    'gold': row.get('gold_tp'),
                    'pred': pred,
                })
            elif row['task'] == 'arc':
                pred = parse_arc_prediction(row.get('response_text') or '')
                task_records.append({
                    'source': row['source'],
                    'gold': row.get('gold_arc'),
                    'pred': pred,
                })

    task = path.stem.split('__')[-1]
    rows = []
    groups = {'overall': task_records}
    by_source = defaultdict(list)
    for rec in task_records:
        by_source[rec['source']].append(rec)
    groups.update(by_source)

    for group_name, records in groups.items():
        if task in {'tp', 'tp_arc_prior'}:
            metrics = tp_exact_metrics(records)
        else:
            metrics = arc_accuracy(records)
        metrics.update({
            'group': group_name,
            'task': task,
            'file': str(path),
        })
        rows.append(metrics)
    return {'rows': rows}


def write_scores(output_dir: Path, score_rows: list[dict], provider: str, model: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    import csv

    all_keys = []
    for row in score_rows:
        for key in row.keys():
            if key not in all_keys:
                all_keys.append(key)

    score_path = output_dir / f'{provider}__{model}__score_summary.csv'
    with open(score_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=all_keys)
        writer.writeheader()
        writer.writerows(score_rows)
    return score_path


def main():
    parser = argparse.ArgumentParser(description='Run or score the live Narrative Discourse benchmark with OpenAI or Gemini models.')
    parser.add_argument('--mode', choices=['run', 'score', 'run_and_score'], default='run_and_score')
    parser.add_argument('--provider', choices=['openai', 'gemini'], required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--tasks', nargs='+', choices=['tp', 'tp_arc_prior', 'arc', 'all'], default=['all'])
    parser.add_argument('--data-root', type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument('--output-dir', default=str(ROOT / 'outputs'))
    parser.add_argument('--limit', type=int)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--sleep-seconds', type=float, default=0.0)
    parser.add_argument('--max-retries', type=int, default=5)
    parser.add_argument('--temperature', type=float, default=0.0)
    parser.add_argument('--reasoning-effort', choices=['minimal', 'low', 'medium', 'high'], default='high')
    parser.add_argument('--gemini-thinking-budget', type=int)
    args = parser.parse_args()

    if 'all' in args.tasks:
        args.tasks = ['tp', 'tp_arc_prior', 'arc']

    narratives, tp_gold, arc_gold = load_dataset(args.data_root)

    raw_paths = []
    if args.mode in {'run', 'run_and_score'}:
        for task in args.tasks:
            raw_paths.append(run_task(args, task, narratives, tp_gold, arc_gold))
    else:
        raw_base = Path(args.output_dir) / 'raw'
        for task in args.tasks:
            path = raw_base / f'{args.provider}__{args.model}__{task}.jsonl'
            if not path.exists():
                raise FileNotFoundError(path)
            raw_paths.append(path)

    if args.mode in {'score', 'run_and_score'}:
        score_rows = []
        for path in raw_paths:
            score_rows.extend(score_raw_file(path)['rows'])
        score_dir = Path(args.output_dir) / 'scores'
        score_path = write_scores(score_dir, score_rows, args.provider, args.model)
        print(f'Wrote scores to {score_path}')


if __name__ == '__main__':
    main()
