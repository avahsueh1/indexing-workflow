"""Collect completed CI artifacts and independently verify source/label agreement."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import csv
import gzip
import json
import math
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
from transformers import AutoTokenizer

from indexing_workflow.benchmarks import coverage_metrics, read_json, write_json
from indexing_workflow.chunking import packed_passages
from indexing_workflow.data import make_passages
from indexing_workflow.graph import EvidenceGraph
from indexing_workflow.grounded_graph import GroundedGraph
from indexing_workflow.neural_benchmark import corpus, prepare, questions
from indexing_workflow.retrieval import BM25, ranked
from benchmarks.validate_neural import validate


def cli_json(*args):
    return json.loads(subprocess.check_output(['gh', *args], text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', type=int)
    args = parser.parse_args()
    request = read_json('benchmarks/collect_neural_run.json')
    run_id = args.run_id or request['run_id']
    repo = os.environ.get('GITHUB_REPOSITORY', 'avahsueh1/indexing-workflow')
    run = cli_json('api', f'repos/{repo}/actions/runs/{run_id}')
    assert run['status'] == 'completed' and run['conclusion'] == 'success', 'Source experiment has not completed successfully'
    assert run['head_sha'] == request['source_commit'], 'Unexpected experiment revision'
    destination = Path('artifacts/collected') / str(run_id)
    destination.mkdir(parents=True, exist_ok=True)
    subprocess.run(['gh', 'run', 'download', str(run_id), '--repo', repo, '--dir', str(destination)], check=True)
    report_paths = {}
    allowed = {'metrics.json', 'RESULTS.md', 'predictions.jsonl.gz', 'per_question.csv.gz', 'event_inventory.json', 'review_candidates.json'}
    for metric in destination.rglob('metrics.json'):
        summary = read_json(metric)
        key = (summary['dataset'], summary['mode'])
        assert key not in report_paths, f'Duplicate artifact {key}'
        out = Path('reports/neural') / key[0] / key[1]
        out.mkdir(parents=True, exist_ok=True)
        for filename in allowed:
            shutil.copyfile(metric.parent / filename, out / filename)
        report_paths[key] = out
    config = read_json('benchmarks/neural_run.json')
    expected = {(d, m) for d in config['datasets'] for m in config['chunk_modes']}
    assert set(report_paths) == expected
    validate()
    tokenizer = AutoTokenizer.from_pretrained(config['encoder'], revision=config['encoder_revision'], trust_remote_code=False)
    token_count = lambda text: len(tokenizer.encode(text, add_special_tokens=True, truncation=False))
    total_predictions = total_hits = total_paths = 0
    review_spans = []
    short_rankings = []
    chunk_rows = {}
    source_hashes = {}
    evaluation_scope = {}
    for dataset in config['datasets']:
        source = prepare(dataset, 'data/raw', config)
        docs = corpus(dataset, 'data/raw')
        docmap = {d.id: d for d in docs}
        assert len(docmap) == len(docs) == source['expected_documents']
        source_hashes[dataset] = source
        for mode in config['chunk_modes']:
            out = report_paths[(dataset, mode)]
            summary = read_json(out / 'metrics.json')
            assert summary['protocol_sha256'] == sha256(Path('benchmarks/neural_run.json').read_bytes()).hexdigest()
            passages = (packed_passages(docs, config['max_words'], token_count, config['packed_max_tokens'])
                        if mode == 'packed' else make_passages(docs, config['max_words']))
            assert len(passages) == summary['index']['passage_count']
            by_id = {p.id: i for i, p in enumerate(passages)}
            assert len(by_id) == len(passages)
            for p in passages:
                assert p.text == docmap[p.document_id].text[p.start:p.end]
            legacy, grounded = EvidenceGraph(passages), GroundedGraph(passages, docs)
            lexical = BM25([p.text for p in passages])
            assert len({e['id'] for e in grounded.events}) == len(grounded.events)
            events = {e['id']: e for e in grounded.events}
            # Reconstructed features use only documents. Labels enter evaluation here.
            qs = {q['id']: q for q in questions(dataset, 'data/raw', docs)}
            assert len(qs) == summary['question_count']
            if dataset not in evaluation_scope:
                counts = [len(q['relevant_documents']) for q in qs.values() if q['answerable']]
                evaluation_scope[dataset] = {
                    'answerable_queries': len(counts), 'null_queries': len(qs)-len(counts),
                    'gold_document_count_mean': float(np.mean(counts)),
                    'gold_document_count_median': float(np.median(counts)),
                    'gold_document_count_max': max(counts),
                    'best_possible_document_recall': {str(k): float(np.mean([min(k, n)/n for n in counts])) for k in config['cutoffs']},
                    'all_gold_possible_fraction': {str(k): float(np.mean([n <= k for n in counts])) for k in config['cutoffs']}}
            with gzip.open(out / 'per_question.csv.gz', 'rt', encoding='utf-8', newline='') as f:
                rows = {(r['question_id'], r['method'], int(r['k'])): r for r in csv.DictReader(f)}
            chunk_rows[(dataset, mode)] = rows
            seen = set()
            with gzip.open(out / 'predictions.jsonl.gz', 'rt', encoding='utf-8') as f:
                for line in f:
                    pred = json.loads(line)
                    qid, method = pred['question_id'], pred['method']
                    assert qid in qs and (qid, method) not in seen
                    seen.add((qid, method))
                    q = qs[qid]
                    if method == 'bm25':
                        expected_hits = ranked(lexical.scores(q['query']))[:10]
                        assert [h['passage_id'] for h in pred['results']] == [passages[i].id for i, _ in expected_hits]
                        assert all(math.isclose(h['score'], score, abs_tol=1e-12) for h, (_, score) in zip(pred['results'], expected_hits))
                    if len(pred['results']) < 10:
                        short_rankings.append({'dataset': dataset, 'mode': mode, 'question_id': qid, 'method': method, 'returned': len(pred['results'])})
                    ids = []
                    for hit in pred['results']:
                        p = passages[by_id[hit['passage_id']]]
                        assert hit['document_id'] == p.document_id
                        ids.append(p.document_id)
                        total_hits += 1
                        path = hit['graph_path']
                        if path:
                            a, b = by_id[path['from_passage']], by_id[path['to_passage']]
                            graph = legacy if method == 'legacy_graph' else grounded
                            eid = path['entity_id']
                            assert eid in graph.by_passage[a] & graph.by_passage[b]
                            assert passages[a].document_id != passages[b].document_id
                            if path['relation'] == 'related_event_candidate':
                                left, right = events[path['source_event']], events[path['target_event']]
                                assert left['passage_id'] == path['from_passage']
                                assert right['passage_id'] == path['to_passage']
                                assert left['action'] == right['action'] == path['action']
                                assert eid in left['participants'] and eid in right['participants']
                                assert path['same_event_asserted'] is False
                            total_paths += 1
                    for k in config['cutoffs']:
                        recorded = rows[(qid, method, k)]
                        assert (recorded['answerable'] == 'True') == q['answerable']
                        for metric, value in coverage_metrics(ids, q['relevant_documents'], k).items():
                            actual = float(recorded[metric]) if recorded[metric] else None
                            assert actual is None if value is None else actual is not None and math.isclose(actual, value, abs_tol=1e-12), (dataset, mode, qid, method, k, metric)
                    total_predictions += 1
            assert seen == {(qid, method) for qid in qs for method in config['methods']}
            # Sanitize the sampled contexts for public provenance: offsets and hashes, no source quotes.
            if mode == 'packed' and dataset in {'multihop', 'scifact'}:
                contexts = [p for p in destination.rglob('review_context.json') if dataset in p.parts and mode in p.parts]
                assert len(contexts) == 1, contexts
                for item in read_json(contexts[0]):
                    assert item['query'] == qs[item['question_id']]['query']
                    record = {k: v for k, v in item.items() if k not in {'query', 'origin', 'target'}}
                    for side in ('origin', 'target'):
                        supplied = item[side]
                        passage = passages[by_id[supplied['id']]]
                        assert supplied == asdict(passage)
                        record[side] = {k: v for k, v in supplied.items() if k != 'text'}
                        record[side]['text_sha256'] = sha256(passage.text.encode()).hexdigest()
                    review_spans.append(record)
            print(f'Independently validated {dataset}/{mode}: labels, source spans and graph proofs', flush=True)
    assert len(review_spans) == 25
    write_json('reports/neural/review_spans.json', review_spans)
    paired = {}
    for dataset in config['datasets']:
        paired[dataset] = {}
        for method in config['methods']:
            paired[dataset][method] = {}
            for k in config['cutoffs']:
                a = chunk_rows[(dataset, 'paragraph')]
                b = chunk_rows[(dataset, 'packed')]
                result = {}
                for metric in ('document_recall', 'all_gold_documents'):
                    delta = np.array([float(b[key][metric]) - float(row[metric]) for key, row in a.items()
                                      if key[1:] == (method, k) and row['answerable'] == 'True'])
                    rng = np.random.default_rng(42)
                    bootstrap = [rng.choice(delta, len(delta), replace=True).mean() for _ in range(2000)]
                    result[metric] = {'packed_minus_paragraph': float(delta.mean()), 'query_bootstrap_95_interval': np.percentile(bootstrap, [2.5, 97.5]).tolist(),
                                      'wins': int((delta > 0).sum()), 'ties': int((delta == 0).sum()), 'losses': int((delta < 0).sum())}
                paired[dataset][method][str(k)] = result
    write_json('reports/neural/chunk_comparisons.json', paired)
    write_json('reports/neural/evaluation_scope.json', evaluation_scope)
    write_json('reports/neural/validation.json', {'source_run_id': run_id, 'source_commit': run['head_sha'],
               'rankings': total_predictions, 'metric_rows': total_predictions * 2, 'returned_passages': total_hits,
               'graph_proofs_checked': total_paths, 'short_rankings': short_rankings, 'bm25_rankings_recomputed': True, 'sampled_passage_pairs_checked': len(review_spans),
               'gold_labels_recomputed': True, 'passages_reconstructed_from_sources': True, 'source_manifests': source_hashes,
               'scope': 'Mechanical source/offset, identity-of-extracted-mention, and gold-score checks. Not semantic event identity, passage entailment, or answer correctness.'})
    print(f'COLLECTION_VALIDATED {total_predictions} rankings / {total_hits} returned passages', flush=True)


if __name__ == '__main__':
    main()
