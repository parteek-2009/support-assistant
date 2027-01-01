import unittest

from server.search import rank_cards


def row(uid, score):
    return (uid, f"fixture/{uid}", f"Text for {uid}", score)


class Ranking(unittest.TestCase):
    def test_fuses_ranks_once_per_card_and_selects_eight(self):
        words = [row("C-1", -10), row("C-2", -5), row("C-3", -5)]
        meaning = [row(f"C-{i}", i / 100) for i in range(2, 13)]
        cards = rank_cards(words, meaning)
        self.assertEqual([card["id"] for card in cards],
                         ["C-2", "C-3", "C-1", "C-4", "C-5", "C-6", "C-7", "C-8"])
        self.assertEqual((cards[1]["bm25"], cards[1]["cosine"]), (2, 2))
        self.assertIsNone(cards[2]["cosine"])
        self.assertIsNone(cards[3]["bm25"])
        self.assertEqual(cards[0]["text"], "Text for C-2")
        self.assertEqual(cards[0]["source"], "fixture/C-2")

    def test_an_incomplete_or_inconsistent_set_blocks_retrieval(self):
        rows = [row(f"C-{i}", i / 100) for i in range(8)]
        with self.assertRaises(ValueError):
            rank_cards([], rows[:-1])
        with self.assertRaises(ValueError):
            rank_cards([("C-0", "different", "different", -1)], rows)


class Retrieval(unittest.TestCase):
    def setUp(self):
        from threading import Barrier
        from unittest.mock import Mock
        from contextlib import nullcontext

        self.model = Mock()
        self.model.query_embed.return_value = iter([[0.25] * 384])
        self.keyword = []
        self.meaning = [row(f"C-{i}", i / 100) for i in range(9)]
        self.overlap = Barrier(2, timeout=3)
        self.query = "colleagues joining my team"
        self.connections = []

        def connect():
            db = Mock(read_only=True)
            self.connections.append(db)

            def execute(sql, params):
                self.assertTrue(db.read_only is True)
                self.assertNotIn(self.query, sql)
                self.overlap.wait()
                if "<@>" in sql:
                    self.assertEqual(params, (self.query,))
                    values = self.keyword
                else:
                    self.assertIn("<=>", sql)
                    self.assertTrue(params[0].startswith("[0.25,"))
                    values = self.meaning
                if isinstance(values, Exception):
                    raise values
                return Mock(fetchall=lambda: values)
            db.execute.side_effect = execute
            return nullcontext(db)

        self.connect = connect

    def test_parallel_queries_allow_empty_keyword_matches(self):
        from server.search import search
        result = search(self.query, self.model, self.connect)
        self.assertEqual(len(self.connections), 2)
        self.assertEqual([card["id"] for card in result["cards"]],
                         ["C-0", "C-1", "C-2", "C-3", "C-4", "C-5", "C-6", "C-7"])
        self.assertTrue(all(card["bm25"] is None for card in result["cards"]))
        for name in ("bm25", "cosine"):
            self.assertGreater(result[name + "_end_ms"], result[name + "_start_ms"])

    def test_empty_meaning_results_block_even_eight_keyword_matches(self):
        from server.search import search, SearchUnavailable
        self.keyword = [row(f"C-{i}", -10 + i) for i in range(8)]
        self.meaning = []
        with self.assertRaises(SearchUnavailable):
            search(self.query, self.model, self.connect)

    def test_either_database_failure_blocks_the_result(self):
        from server.search import search, SearchUnavailable
        for branch in ("keyword", "meaning"):
            with self.subTest(branch=branch):
                with self.assertRaises(SearchUnavailable) as caught:
                    setattr(self, branch, TimeoutError("private connection details"))
                    search(self.query, self.model, self.connect)
                self.assertNotIn("private", str(caught.exception))
                self.keyword = []
                self.model.query_embed.return_value = iter([[0.25] * 384])

    def test_invalid_embedding_blocks_meaning_search_before_query(self):
        from server.search import search, SearchUnavailable
        from threading import Barrier
        self.overlap = Barrier(1)
        self.model.query_embed.return_value = iter([[0.0] * 384])
        with self.assertRaises(SearchUnavailable):
            search(self.query, self.model, self.connect)
        self.assertEqual(len(self.connections), 1)
