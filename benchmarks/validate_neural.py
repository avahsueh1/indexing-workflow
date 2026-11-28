"""Check saved neural predictions, per-question scores and aggregate agreement."""
import csv
import gzip
import json
import math
from pathlib import Path

from indexing_workflow.neural_benchmark import summarize


def validate(root='reports/neural'):
    total_predictions = 0
    expected = {'multihop': 2556, 'scifact': 300, 'nfcorpus': 323}
    reports = sorted(Path(root).glob('*/*/metrics.json'))
    if len(reports) != 6:
        raise AssertionError(f'Expected six experiment reports, found {len(reports)}')
    protocols = set()
    for file in reports:
        summary = json.loads(file.read_text(encoding='utf-8'))
        protocols.add(summary['protocol_sha256'])
        methods = summary['config']['methods']
        n = expected[summary['dataset']]
        assert summary['question_count'] == n
        assert summary['index']['document_count'] == summary['source']['expected_documents']
        assert summary['cost']['paid_api_calls'] == 0
        assert summary['citation_offset_integrity'] == 1
        with gzip.open(file.parent/'predictions.jsonl.gz', 'rt', encoding='utf-8') as f:
            predictions = [json.loads(line) for line in f]
        keys = {(p['question_id'], p['method']) for p in predictions}
        assert len(keys) == len(predictions) == n * len(methods)
        assert len({p['question_id'] for p in predictions}) == n
        assert {p['method'] for p in predictions} == set(methods)
        for p in predictions:
            count = len(p['results'])
            assert 0 <= count <= 10
            assert p['method'] == 'bm25' or count == 10
            assert len({h['passage_id'] for h in p['results']}) == count
            assert isinstance(p['abstained'], bool)
            for h in p['results']:
                assert h['passage_id'].split(':')[0] == h['document_id']
                assert math.isfinite(h['score'])
                if h['graph_path']:
                    assert h['graph_path']['to_passage'] == h['passage_id']
        with gzip.open(file.parent/'per_question.csv.gz', 'rt', encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == len(predictions) * 2
        assert len({(r['question_id'], r['method'], r['k']) for r in rows}) == len(rows)
        assert {(r['question_id'], r['method']) for r in rows} == keys
        assert {r['k'] for r in rows} == {'5', '10'}
        pmap = {(p['question_id'], p['method']): p for p in predictions}
        for row in rows:
            row['k'] = int(row['k'])
            for key in ('answerable', 'abstained'):
                assert row[key] in {'True', 'False'}
                row[key] = row[key] == 'True'
            assert row['abstained'] == pmap[(row['question_id'], row['method'])]['abstained']
            for key in ('document_recall', 'all_gold_documents', 'unique_gold_precision', 'novel_document_ndcg'):
                row[key] = float(row[key]) if row[key] else None
                assert row[key] is None or 0 <= row[key] <= 1
        lookup = {(r['question_id'], r['method'], r['k']): r for r in rows}
        for qid, method in keys:
            a, b = lookup[(qid, method, 5)], lookup[(qid, method, 10)]
            assert a['answerable'] == b['answerable']
            if a['answerable']:
                assert a['document_recall'] <= b['document_recall']
                assert a['all_gold_documents'] <= b['all_gold_documents']
        for method in methods:
            for k in (5, 10):
                calculated = summarize([r for r in rows if r['method'] == method and r['k'] == k])
                recorded = summary['metrics'][method][str(k)]
                for key, value in calculated.items():
                    assert value is None and recorded[key] is None or value is not None and math.isclose(value, recorded[key], abs_tol=1e-12), (file, method, k, key)
        for candidate in json.loads((file.parent/'review_candidates.json').read_text()):
            prediction = pmap[(candidate['question_id'], 'event_graph_rerank')]
            assert any(h['graph_path'] and h['graph_path']['from_passage'] == candidate['from_passage'] and h['passage_id'] == candidate['to_passage'] for h in prediction['results'])
        total_predictions += len(predictions)
        print(f"Validated {summary['dataset']}/{summary['mode']}: {len(predictions)} rankings")
    assert len(protocols) == 1, 'Mixed frozen protocols'
    print(f'Validated {total_predictions} rankings and {total_predictions * 2} metric rows; aggregate agreement checked.')
    print('This check does not independently establish passage entailment or gold annotation correctness.')


if __name__ == '__main__':
    validate()
