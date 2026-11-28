import json
from pathlib import Path
import re
import tempfile
import unittest

import numpy as np

from indexing_workflow.chunking import packed_passages
from indexing_workflow.data import Document, make_passages
from indexing_workflow.grounded_graph import GroundedGraph, alias_valid
from indexing_workflow.neural_workflow import NeuralWorkflow, rerank_candidates


class FakeEncoder:
    max_seq_length = 512

    @property
    def tokenizer(self):
        return self

    def encode(self, texts, **kwargs):
        if isinstance(texts, str):
            return list(range(len(texts.split()) + 2))
        out = np.array([[1. + t.lower().count('recall'), 1. + t.lower().count('launch'), 1.] for t in texts])
        return out / np.linalg.norm(out, axis=1, keepdims=True)


class FakeReranker:
    def predict(self, pairs, **kwargs):
        return np.array([len(set(q.lower().split()) & set(p.lower().split())) for q, p in pairs])


class NeuralTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path('benchmarks/neural_run.json').read_text())
        self.docs = [Document('a', 'x', 'A', 'Acme Corp announced a recall on May 2, 2024.\n\nThe product failed.', published='2024-05-03'),
                     Document('b', 'x', 'B', 'Acme Corp did not announce a recall.\n\nBright Labs will launch a product.', published='2024-05-04')]

    def test_packing_exact_offsets_and_complete_words(self):
        doc = Document('a', 'x', '', '  One two.\n\nThree four five.\n\nSix seven eight nine ten.')
        passages = packed_passages([doc], 6, lambda s: 2*len(s.split()), 8)
        self.assertEqual(' '.join(p.text for p in passages).split(), doc.text.split())
        for p in passages:
            self.assertEqual(p.text, doc.text[p.start:p.end])
            self.assertLessEqual(len(p.text.split()), 4)
        self.assertEqual(len({p.id for p in passages}), len(passages))
        self.assertLess(len(packed_passages(self.docs)), len(make_passages(self.docs)))

    def test_alias_validation_and_bad_entity_regressions(self):
        self.assertFalse(alias_valid('Date Kickoff', 'ET'))
        self.assertTrue(alias_valid('Hipgnosis Songs Fund', 'HSF'))
        doc = Document('x', 'x', '', 'Date Kickoff (ET)\n\nCONCLUSIONS: CEO AOR OH 25(OH)D.\n\nOn Wall Street, Hipgnosis Songs Fund (HSF) reported growth.')
        graph = GroundedGraph(make_passages([doc]), [doc])
        canonical = {e['canonical'] for e in graph.entities.values()}
        self.assertNotIn('et', canonical)
        for generic in ('conclusions', 'ceo', 'aor', 'oh', 'on wall street', 'date kickoff'):
            self.assertNotIn(generic, canonical)
        self.assertIn('25(oh)d', canonical)
        self.assertIn('wall street', canonical)
        self.assertIn('hipgnosis songs fund', canonical)
        self.assertEqual(len(graph.rejected_aliases), 1)

    def test_same_sentence_action_has_one_event_record(self):
        docs = [Document('a', 'x', '', 'Acme Corp reported growth and reported profits.')]
        graph = GroundedGraph(make_passages(docs), docs)
        self.assertEqual(len(graph.events), 1)

    def test_events_keep_polarity_dates_and_citations(self):
        passages = make_passages(self.docs)
        graph = GroundedGraph(passages, self.docs)
        events = graph.events
        self.assertTrue(any(e['negated'] for e in events))
        self.assertTrue(any(e['uncertain'] for e in events))
        for event in events:
            doc = next(d for d in self.docs if d.id == event['document_id'])
            self.assertEqual(event['quote'], doc.text[event['start']:event['end']])
            self.assertEqual(event['publication_date'], doc.published)
        self.assertIn('May 2, 2024', events[0]['event_date_mentions'])
        _, paths = graph.expand([(0, 1.)], 'Acme Corp recall', events=True)
        self.assertTrue(any(p['relation'] == 'related_event_candidate' and p['same_event_asserted'] is False for p in paths.values()))
        self.assertTrue(any(p.get('polarity_matches') is False for p in paths.values()))

    def test_candidate_budget_and_no_invented_passages(self):
        self.assertEqual(rerank_candidates([(2, .9), (1, .8)], {1: 5, 2: 4, 99: 100}), [(1, 5.), (2, 4.)])
        engine = NeuralWorkflow(self.docs, self.config, 'packed', FakeEncoder(), FakeReranker())
        result = engine.search('Acme Corp recall')
        for row in result['methods'].values():
            self.assertTrue(all(h['document_id'] in {'a', 'b'} for h in row['results']))
        self.assertLessEqual(result['reranker_unique_pairs'], len(engine.passages))
        with self.assertRaises(ValueError):
            engine.search('recall', ['hybrid_rerank'], top_k=21)

    def test_saved_index_roundtrip_and_tampering(self):
        engine = NeuralWorkflow(self.docs, self.config, 'packed', FakeEncoder(), FakeReranker())
        with tempfile.TemporaryDirectory() as tmp:
            engine.save(tmp)
            loaded = NeuralWorkflow.load(tmp, FakeEncoder(), FakeReranker())
            self.assertEqual(engine.search('recall')['methods'], loaded.search('recall')['methods'])
            self.assertEqual({p.name for p in Path(tmp).iterdir()}, {'state.json', 'documents.json', 'passages.json', 'vectors.npy'})
            with (Path(tmp)/'passages.json').open('a') as f:
                f.write(' ')
            with self.assertRaisesRegex(ValueError, 'fingerprint'):
                NeuralWorkflow.load(tmp, FakeEncoder(), FakeReranker())


    def test_graph_response_cites_both_ends_when_only_one_hit_is_returned(self):
        from indexing_workflow.neural_benchmark import attach_citations
        engine = NeuralWorkflow(self.docs, self.config, 'packed', FakeEncoder(), FakeReranker())
        response = attach_citations(engine, engine.search('Acme Corp recall', ['event_graph_rerank'], top_k=1))
        hits = response['methods']['event_graph_rerank']['results']
        self.assertEqual(len(hits), 1)
        evidence = hits[0]['connection_evidence']
        self.assertNotEqual(evidence['origin']['document_id'], evidence['target']['document_id'])
        self.assertEqual(evidence['target']['id'], hits[0]['passage_id'])
        for citation in evidence.values():
            doc = next(d for d in self.docs if d.id == citation['document_id'])
            self.assertEqual(citation['text'], doc.text[citation['start']:citation['end']])
        self.assertIn('not automatically verified', response['interpretation'])


if __name__ == '__main__':
    unittest.main()
