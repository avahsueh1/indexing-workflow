"""Revisit the original 25 paths with the corrected document-only mention graph.

This is a development regression audit, not a fresh precision estimate or neural
retrieval comparison. It uses the original paragraph boundaries and single seeds.
"""
from collections import Counter
import json
from pathlib import Path

from indexing_workflow.benchmarks import load_corpus, load_questions, write_json
from indexing_workflow.data import make_passages
from indexing_workflow.grounded_graph import GroundedGraph


def main():
    old = json.loads(Path('benchmarks/connection_review.json').read_text(encoding='utf-8'))
    results = []
    for dataset in ('multihop', 'scifact'):
        docs = load_corpus(dataset, 'data/raw')
        passages = make_passages(docs)
        graph = GroundedGraph(passages, docs)
        assert len(graph.events) == len({e['id'] for e in graph.events})
        by_id = {p.id: i for i, p in enumerate(passages)}
        queries = {q['id']: q['query'] for q in load_questions(dataset, 'data/raw', docs)}
        for case in old['cases']:
            if case['dataset'] != dataset:
                continue
            a, b = by_id[case['origin']['id']], by_id[case['target']['id']]
            shared = sorted(graph.entities[e]['canonical'] for e in graph.by_passage[a] & graph.by_passage[b])
            expanded, paths = graph.expand([(a, 1.)], queries[case['question_id']], limit=len(passages), events=True)
            results.append({'id': case['id'], 'old_entity': case['entity'], 'old_entity_judgment': case['entity_resolution'],
                            'old_target_judgment': case['target_usefulness'], 'origin': passages[a].id, 'target': passages[b].id,
                            'old_canonical_still_shared': case['entity'] in shared,
                            'corrected_shared_candidates': shared, 'eligible_from_single_original_seed': b in paths,
                            'new_candidate_proof': paths.get(b)})
    result = {'scope': __doc__, 'cases': results,
              'old_entity_proof_retained': sum(r['old_canonical_still_shared'] for r in results),
              'pair_still_has_any_shared_candidate': sum(bool(r['corrected_shared_candidates']) for r in results),
              'pair_eligible_from_original_single_seed': sum(r['eligible_from_single_original_seed'] for r in results),
              'known_error_proofs_removed': Counter(r['old_entity_judgment'] for r in results
                                                   if r['old_entity_judgment'] != 'correct_shared_entity' and not r['old_canonical_still_shared'])}
    write_json('reports/neural/prior_audit_regressions.json', result)
    print(json.dumps({k: v for k, v in result.items() if k not in {'cases', 'scope'}}, indent=2))
    print('Saved development regression audit; not a new precision estimate.')


if __name__ == '__main__':
    main()
