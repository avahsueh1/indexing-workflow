"""Frozen neural ablations, fresh-corpus evaluation, and reusable local queries."""
import argparse
from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256, md5
import csv
import gzip
import io
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import urllib.request
import zipfile

import numpy as np

from .benchmarks import download, load_corpus, load_questions, read_json, read_jsonl, write_json, coverage_metrics
from .data import Document, read_documents
from .neural_workflow import NeuralWorkflow, load_models


def prepare(name, raw, config):
    if name != 'nfcorpus':
        specs = read_json('benchmarks/sources.json')
        download(specs, [name], raw)
        return specs[name]
    spec = config['nfcorpus']
    root = Path(raw) / name
    root.mkdir(parents=True, exist_ok=True)
    archive = root / 'source.zip'
    if not archive.exists():
        with urllib.request.urlopen(spec['url'], timeout=120) as response:
            archive.write_bytes(response.read())
    content = archive.read_bytes()
    if md5(content).hexdigest() != spec['published_md5']:
        raise ValueError('NFCorpus published archive checksum mismatch')
    files = []
    with zipfile.ZipFile(io.BytesIO(content)) as source:
        for name in ('corpus.jsonl', 'queries.jsonl', 'qrels/test.tsv'):
            data = source.read('nfcorpus/' + name)
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            files.append({'path': name, 'sha256': sha256(data).hexdigest()})
    return {**spec, 'archive_sha256': sha256(content).hexdigest(), 'files': files}


def corpus(name, raw):
    if name != 'nfcorpus':
        return load_corpus(name, raw)
    return [Document('nf-' + str(r['_id']), name, r['title'], r['title'] + '\n' + r['text'],
                     r.get('metadata', {}).get('url', '') or 'https://huggingface.co/datasets/BeIR/nfcorpus', 'public_benchmark')
            for r in read_jsonl(Path(raw) / name / 'corpus.jsonl')]


def questions(name, raw, documents):
    if name != 'nfcorpus':
        return load_questions(name, raw, documents)
    root = Path(raw) / name
    queries = {str(r['_id']): r['text'] for r in read_jsonl(root / 'queries.jsonl')}
    qrels = defaultdict(set)
    with (root / 'qrels/test.tsv').open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            if float(row['score']) > 0:
                qrels[row['query-id']].add('nf-' + row['corpus-id'])
    valid = {d.id for d in documents}
    if any(not relevant <= valid for relevant in qrels.values()):
        raise ValueError('NFCorpus qrels reference absent documents')
    return [{'id': 'nf-q' + qid, 'query': queries[qid], 'category': 'nutrition_query', 'answerable': True,
             'relevant_documents': sorted(relevant)} for qid, relevant in sorted(qrels.items())]


def summarize(rows):
    positive = [r for r in rows if r['answerable']]
    negative = [r for r in rows if not r['answerable']]
    return {'questions': len(rows), 'answerable': len(positive), 'unanswerable': len(negative),
            **{key: statistics.mean(r[key] for r in positive) if positive else None
               for key in ('document_recall', 'all_gold_documents', 'unique_gold_precision', 'novel_document_ndcg')},
            'abstention_recall': statistics.mean(r['abstained'] for r in negative) if negative else None,
            'false_abstention_rate': statistics.mean(r['abstained'] for r in positive) if positive else None,
            'unsupported_accepted': sum(not r['abstained'] for r in negative),
            'answerable_rejected': sum(r['abstained'] for r in positive)}


def comparisons(rows, config):
    result = {}
    for candidate, baseline in [('hybrid_rerank', 'hybrid'), ('dense', 'bm25'),
                                ('filtered_graph_rerank', 'hybrid_rerank'), ('event_graph_rerank', 'hybrid_rerank'),
                                ('event_graph_rerank', 'filtered_graph_rerank'), ('legacy_graph', 'hybrid')]:
        result[candidate + '_minus_' + baseline] = {}
        for k in config['cutoffs']:
            selected = {(r['question_id'], r['method']): r for r in rows if r['answerable'] and r['k'] == k}
            diffs = {}
            for metric in ('document_recall', 'all_gold_documents'):
                delta = np.array([r[metric] - selected[(qid, baseline)][metric] for (qid, method), r in selected.items() if method == candidate])
                rng = np.random.default_rng(42)
                samples = [rng.choice(delta, len(delta), replace=True).mean() for _ in range(2000)]
                diffs[metric] = {'delta': float(delta.mean()), 'query_bootstrap_95_interval': np.percentile(samples, [2.5, 97.5]).tolist(),
                                 'wins': int((delta > 0).sum()), 'ties': int((delta == 0).sum()), 'losses': int((delta < 0).sum())}
            result[candidate + '_minus_' + baseline][str(k)] = diffs
    return result


def report(summary, path):
    lines = [f"# {summary['dataset']} / {summary['mode']}", '',
             f"{summary['index']['document_count']} documents; {summary['index']['passage_count']} passages; {summary['question_count']} queries.", '',
             'Document recall counts unique gold documents within the first k passages. It does not verify passage support. NFCorpus labels relevant documents, not a jointly required evidence set; this is not official BEIR document-ranked scoring.', '',
             '| Method | Recall@5 | Recall@10 | All gold@10 | Null rejection | False rejection | Median standalone ms |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for method, metrics in summary['metrics'].items():
        m = metrics['10']
        null = 'N/A' if m['abstention_recall'] is None else f"{m['abstention_recall']:.4f}"
        lines.append(f"| {method} | {metrics['5']['document_recall']:.4f} | {m['document_recall']:.4f} | {m['all_gold_documents']:.4f} | {null} | {m['false_abstention_rate']:.4f} | {summary['standalone_timing'][method]['median_ms']:.2f} |")
    lines += ['', 'Timing replays the first 10 dataset questions per method without a query embedding or reranker score cache. Model loading and index building are excluded. Exhaustive evaluation shares encodings and reranker pairs across methods; its wall time must not be interpreted as standalone latency.', '',
              f"Index construction: {summary['index']['index_seconds']:.2f}s. Model loading: {summary['model_load_seconds']:.2f}s. Evaluation: {summary['evaluation_seconds']:.2f}s. Index size: {summary['index_disk_bytes']/1024**2:.2f} MiB.", '',
              'Zero paid API calls. Hardware/CI, downloads and labor are excluded from API cost. See metrics.json for frozen settings, model revisions, stage costs, paired comparisons and runtime packages.', '',
              'The unchanged abstention heuristic measures lexical coverage, not factual support. Reranker logits are relevance scores, not probabilities. Graph events and shared mentions are review candidates, not validated identity, causality or contradictions.', '',
              'MultiHop-RAG and SciFact are development diagnostics. NFCorpus was not used for tuning this experiment, but absence from pretrained-model training data is not established. Bootstrap intervals resample dependent questions and are descriptive, not independent-event confidence guarantees.', '']
    Path(path).write_text('\n'.join(lines), encoding='utf-8')


def run(args, config):
    source = prepare(args.dataset, args.raw, config)
    docs = corpus(args.dataset, args.raw)
    if len(docs) != source['expected_documents']:
        raise ValueError('Wrong document count')
    start = time.perf_counter()
    encoder, reranker = load_models(config)
    model_load_s = time.perf_counter() - start
    engine = NeuralWorkflow(docs, config, args.mode, encoder, reranker)
    out = Path(args.output) / args.dataset / args.mode
    out.mkdir(parents=True, exist_ok=True)
    index = Path(args.artifacts) / args.dataset / args.mode
    engine.save(index / 'index')
    # Evaluation is deliberately opened AFTER the document-only index is saved.
    qs = questions(args.dataset, args.raw, docs)
    if len(qs) != source['expected_queries']:
        raise ValueError('Wrong query count')
    print(f"INDEX_READY {args.dataset}/{args.mode}: {len(docs)} documents, {len(engine.passages)} passages; {len(qs)} queries", flush=True)
    start = time.perf_counter()
    vectors = engine.encode_queries([q['query'] for q in qs])
    encode_s = time.perf_counter() - start
    rows, paths = [], {}
    total_pairs, shared_rerank_s = 0, 0.
    valid = {d.id: d for d in docs}
    for p in engine.passages:
        if valid[p.document_id].text[p.start:p.end] != p.text:
            raise ValueError('Invalid citation offset')
    for method in config['methods']:
        engine.search(qs[0]['query'], [method])
    with gzip.open(out / 'predictions.jsonl.gz', 'wt', encoding='utf-8') as f:
        for n, (q, vector) in enumerate(zip(qs, vectors)):
            response = engine.search(q['query'], vector=vector)
            total_pairs += response['reranker_unique_pairs']
            shared_rerank_s += response['shared_rerank_seconds']
            for method, prediction in response['methods'].items():
                ids = [p['document_id'] for p in prediction['results']]
                for k in config['cutoffs']:
                    rows.append({'question_id': q['id'], 'category': q['category'], 'answerable': q['answerable'],
                                 'method': method, 'k': k, **coverage_metrics(ids, q['relevant_documents'], k),
                                 'abstained': prediction['abstained']})
                f.write(json.dumps({'question_id': q['id'], 'method': method, **prediction}) + '\n')
                if method == 'event_graph_rerank':
                    for rank, hit in enumerate(prediction['results'], 1):
                        path = hit['graph_path']
                        if path:
                            key = '|'.join([path['from_passage'], path['to_passage'], path['entity_id']])
                            paths.setdefault(key, {'sample_key': sha256(key.encode()).hexdigest(), 'dataset': args.dataset,
                                                   'mode': args.mode, 'question_id': q['id'], 'rank': rank, **path})
            if (n + 1) % 100 == 0:
                print(f"PROGRESS {args.dataset}/{args.mode} {n+1}/{len(qs)} elapsed={time.perf_counter()-start:.1f}s pairs={total_pairs}", flush=True)
    evaluation_s = time.perf_counter() - start
    with gzip.open(out / 'per_question.csv.gz', 'wt', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metrics = {m: {str(k): summarize([r for r in rows if r['method'] == m and r['k'] == k])
                   for k in config['cutoffs']} for m in config['methods']}
    standalone = {}
    for method in config['methods']:
        times = []
        for q in qs[:10]:
            t = time.perf_counter()
            engine.search(q['query'], [method])
            times.append(1000 * (time.perf_counter() - t))
        standalone[method] = {'n': len(times), 'median_ms': statistics.median(times), 'p95_ms': float(np.percentile(times, 95)), 'milliseconds': times}
    candidates = sorted(paths.values(), key=lambda p: p['sample_key'])
    event = [p for p in candidates if p['relation'] == 'related_event_candidate'][:5]
    selected = event + [p for p in candidates if p not in event][:(15 if args.dataset == 'multihop' else 10)-len(event)]
    write_json(out / 'review_candidates.json', selected)
    lookup = {p.id: p for p in engine.passages}
    write_json(index / 'review_context.json', [{**p, 'query': next(q['query'] for q in qs if q['id'] == p['question_id']),
                                             'origin': asdict(lookup[p['from_passage']]), 'target': asdict(lookup[p['to_passage']])} for p in selected])
    # Public event inventory excludes source quotes; excerpts remain in the local index.
    write_json(out / 'event_inventory.json', [{k: v for k, v in e.items() if k != 'quote'} for e in engine.graph.events])
    summary = {'dataset': args.dataset, 'mode': args.mode, 'question_count': len(qs), 'source': source,
               'config': config, 'protocol_sha256': sha256(Path(args.config).read_bytes()).hexdigest(),
               'index': engine.metadata, 'index_disk_bytes': sum(p.stat().st_size for p in (index/'index').iterdir()),
               'model_load_seconds': model_load_s, 'evaluation_seconds': evaluation_s, 'query_batch_encode_seconds': encode_s,
               'shared_reranker_seconds': shared_rerank_s, 'unique_query_passage_reranker_pairs': total_pairs,
               'metrics': metrics, 'standalone_timing': standalone, 'comparisons': comparisons(rows, config),
               'by_category': {category: {m: summarize([r for r in rows if r['category'] == category and r['method'] == m and r['k'] == 10])
                                         for m in config['methods']} for category in sorted({q['category'] for q in qs})},
               'all_gold_possible_at_10_fraction': statistics.mean(len(q['relevant_documents']) <= 10 for q in qs if q['answerable']),
               'distinct_graph_paths': len(paths), 'citation_offset_integrity': 1.0,
               'cost': {'paid_api_calls': 0, 'api_usd': 0, 'excludes': 'CPU/CI billing, electricity, downloads and labor'},
               'runtime': {'python': sys.version, 'platform': platform.platform(), 'packages': subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'], text=True).splitlines()}}
    write_json(out / 'metrics.json', summary)
    report(summary, out / 'RESULTS.md')
    print('COMPLETE ' + str(out), flush=True)



def attach_citations(engine, response):
    """Make every returned connection inspectable without resolving opaque IDs."""
    lookup = {p.id: p for p in engine.passages}
    events = {event['id']: event for event in engine.graph.events}
    for prediction in response['methods'].values():
        for hit in prediction['results']:
            hit['citation'] = asdict(lookup[hit['passage_id']])
            path = hit['graph_path']
            if path:
                hit['connection_evidence'] = {
                    'origin': asdict(lookup[path['from_passage']]),
                    'target': asdict(lookup[path['to_passage']])}
                if path['relation'] == 'related_event_candidate':
                    hit['event_candidates'] = [events[path['source_event']], events[path['target_event']]]
    response['interpretation'] = 'Source passages and candidate connections; factual answer support is not automatically verified. The abstention flag is a lexical-coverage heuristic.'
    return response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', default='benchmarks/neural_run.json')
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('run')
    p.add_argument('--dataset', required=True, choices=['multihop', 'scifact', 'nfcorpus'])
    p.add_argument('--mode', required=True, choices=['paragraph', 'packed'])
    p.add_argument('--raw', default='data/raw')
    p.add_argument('--output', default='reports/neural')
    p.add_argument('--artifacts', default='artifacts/neural')
    p = sub.add_parser('index')
    p.add_argument('input')
    p.add_argument('--output', required=True)
    p.add_argument('--mode', choices=['paragraph', 'packed'], default='packed')
    p = sub.add_parser('query')
    p.add_argument('index')
    p.add_argument('query')
    p.add_argument('--method', default='hybrid_rerank')
    p.add_argument('--top-k', type=int, default=5)
    p = sub.add_parser('stories')
    p.add_argument('index')
    p.add_argument('--limit', type=int, default=10)
    args = parser.parse_args()
    config = read_json(args.config)
    if args.command == 'run':
        run(args, config)
    elif args.command == 'index':
        engine = NeuralWorkflow(read_documents(args.input), config, args.mode, *load_models(config))
        engine.save(args.output)
        print(json.dumps(engine.metadata, indent=2))
    else:
        engine = NeuralWorkflow.load(args.index)
        if args.command == 'stories':
            print(json.dumps(engine.graph.story_bundles(args.limit), indent=2))
        else:
            response = engine.search(args.query, [args.method], top_k=args.top_k)
            print(json.dumps(attach_citations(engine, response), indent=2))


if __name__ == '__main__':
    main()
