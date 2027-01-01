import unittest

from server.privacy import verified_quote


class Privacy(unittest.TestCase):
    def test_unsafe_field_does_not_discard_safe_siblings_or_search(self):
        from unittest.mock import Mock
        from server.tracing import export

        client = Mock()
        root = client.start_observation.return_value
        root.trace_id = "fixture"
        query = "password: [private value]"
        cards = [{"id": f"C-{n}", "bm25": n, "cosine": 9 - n} for n in range(1, 9)]
        result = export(client, {"input": {"message": "https://example.org/customer"},
                                 "output": {"issues": [{"label": "kb", "query": query}]},
                                 "searches": [{"query": query, "cards": cards, "duration_ms": 53}],
                                 "cost_usd": 0.0001, "duration_ms": 100})
        self.assertEqual(result, "fixture")
        data = client.start_observation.call_args.kwargs
        self.assertEqual(data["output"], {"issues": [{"label": "kb"}]})
        self.assertEqual(data["metadata"], {"cost_usd": 0.0001, "duration_ms": 100})
        search = root.start_observation.call_args.kwargs
        self.assertEqual(search["metadata"], {"duration_ms": 53})
        self.assertEqual(search["output"], {"cards": cards})
        self.assertNotIn("query", search["input"] or {})
        self.assertNotIn("private value", str(client.mock_calls))
        self.assertNotIn("example.org", str(client.mock_calls))

    def test_ordinary_password_and_api_key_questions_retain_search_evidence(self):
        from unittest.mock import Mock
        from server.tracing import export

        cards = [{"id": f"C-{n}", "bm25": n, "cosine": 9 - n} for n in range(1, 9)]
        for query in ("Growth plan password reset", "Can I change my API key?"):
            with self.subTest(query=query):
                client = Mock()
                root = client.start_observation.return_value
                root.trace_id = "fixture"
                result = export(client, {"output": {"issues": [{"label": "kb", "query": query}]},
                                         "searches": [{"query": query, "cards": cards}]})
                self.assertEqual(result, "fixture")
                search = root.start_observation.call_args.kwargs
                self.assertEqual(search["input"]["query"], query)
                self.assertEqual(search["output"]["cards"], cards)

    def test_personal_details_never_reach_any_observation(self):
        from unittest.mock import Mock
        from server.tracing import export

        client = Mock()
        client.start_observation.return_value.trace_id = "fixture"
        query = "Growth Plan seats for maya chen account 4172"
        data = {
            "input": {"message": "billing profile for Morgan"},
            "output": {"issues": [{"label": "kb", "query": query},
                                  {"label": "unclear", "question": "Where is Élodie?",
                                   "private_reason": "workspace oak-tree"}]},
            "searches": [{"query": query, "cards": [{"id": "C-111", "bm25": 1, "cosine": 2}]}],
            "feedback": {"comment": "contact SAM and +1\u2011212\u2011555\u20110100"},
        }
        self.assertEqual(export(client, data), "fixture")
        sent = str(client.mock_calls)
        for private in ("maya", "chen", "4172", "Morgan", "Élodie", "oak-tree", "SAM", "0100"):
            self.assertNotIn(private, sent)
        self.assertIn("Growth Plan seats", sent)
        self.assertIn("C-111", sent)
        self.assertEqual(data["searches"][0]["query"], query)

    def test_contact_next_to_policy_date_is_masked_without_losing_the_date(self):
        for phone in ("212-555-0100", "+1\u2011212\u2011555\u20110100", "212 555 0100"):
            for line, expected in (
                (f"2026-09-01 {phone} jane@example.org", "2026-09-01 [phone] [email]"),
                (f"{phone} 2026-09-01", "[phone] 2026-09-01"),
            ):
                with self.subTest(line=line):
                    self.assertEqual(verified_quote(line, line), expected)
        self.assertEqual(verified_quote("2026-02-31", "2026-02-31"), "[phone]")
        self.assertEqual(verified_quote("12026-09-01", "12026-09-01"), "[phone]")

    def test_mask_only_after_exact_match(self):
        line = "Effective 2026-09-01, call +1 (212) 555-0100 or jane@example.org"
        self.assertEqual(verified_quote(line, line),
                         "Effective 2026-09-01, call [phone] or [email]")
        for changed in ("", " ", "2026-09-02", "jo@example.org", "+1 (212) 555-0199"):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                verified_quote(line, changed)

    def test_export_uses_only_safe_fields_in_every_stage(self):
        from server.privacy import safe_trace
        contact = "jane@example.org +44 20 7946 0958"
        raw = {"input": {"message": contact, "customer_id": "customer-22"},
               "output": {"issues": [{"label": "kb", "query": contact}]},
               "feedback": {"comment": contact},
               "error": "exception contains " + contact,
               "cards": [{"id": "C-123", "source": "https://example.org/jane",
                          "bm25": None, "cosine": 1, "text": contact}]}
        masked = "[email] [phone]"
        self.assertEqual(safe_trace(raw), {
            "input": {"message": masked},
            "output": {"issues": [{"label": "kb", "query": masked}]},
            "feedback": {"comment": masked},
            "error": "unavailable",
            "cards": [{"id": "C-123", "bm25": None, "cosine": 1}]})
        self.assertEqual(raw["input"]["message"], contact)

    def test_no_safe_content_or_invalid_metadata_blocks_export(self):
        from server.privacy import safe_trace
        for data in (
            {"output": {"query": "Bearer private-value"}},
            {"feedback": {"comment": "https://company.test/contact"}},
            {"input": {"message": "workspace_id=unknown"}},
            {"output": {"query": "call +-1/212/555/0100"}},
            {"output": {"query": "a@internal"}},
            {"cards": [{"id": "my@example.org"}]},
            {"cards": [{"cosine": "customer-202"}]},
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                safe_trace(data)

    def test_secret_with_an_innocent_shape_is_never_sent(self):
        import os
        import secrets
        from unittest.mock import Mock, patch
        from server.tracing import export

        client = Mock()
        value = secrets.token_hex(6)
        with patch.dict(os.environ, VESPER_PASSCODE=value):
            self.assertIsNone(export(client, {"output": {"query": value}}))
        self.assertFalse(client.mock_calls)

    def test_only_masked_trace_reaches_langfuse(self):
        from unittest.mock import Mock
        from server.tracing import export

        client = Mock()
        root = client.start_observation.return_value
        root.trace_id = "trace"
        data = {"input": {"message": "qa@example.org", "customer_id": "person"},
                "output": {"quote": ("On 2026-09-01", "2026-09-01")},
                "feedback": {"comment": "+1 212 555 0123"}}
        self.assertEqual(export(client, data), "trace")
        payload = client.start_observation.call_args.kwargs
        self.assertEqual(payload["input"], {"message": "[email]"})
        self.assertEqual(payload["output"], {"quote": "2026-09-01"})
        self.assertEqual(payload["metadata"]["feedback"], {"comment": "[phone]"})
        client.start_observation.side_effect = TimeoutError
        self.assertIsNone(export(client, data))

    def test_export_requires_source_for_a_quotation(self):
        from unittest.mock import Mock
        from server.tracing import export
        client = Mock()
        self.assertIsNone(export(client, {"output": {"quote": "unverified text"}}))
        self.assertFalse(client.mock_calls)

    def test_personal_identifiers_copied_by_model_cannot_pass_as_query_text(self):
        from server.privacy import safe_trace
        for query in ("Jane Doe's sending account", "sender for customer C-0123",
                      "workspace ws_ab12cd34", "ticket 66212", "first.last%tag@example.org"):
            with self.subTest(query=query):
                try:
                    clean = safe_trace({"query": query})["query"]
                except ValueError:
                    continue
                self.assertFalse(any(part in clean for part in
                                    ("Jane", "C-0123", "ws_ab12cd34", "66212", "first.last")))

    def test_unrecognized_name_does_not_lose_the_ranks(self):
        from server.privacy import safe_trace
        safe = safe_trace({"query": "Jane Doe asks about Growth Plan seats",
                           "cards": [{"id": "doc-team-seats-1", "bm25": 1, "cosine": 2}]})
        self.assertNotIn("Jane", safe["query"])
        self.assertIn("seats", safe["query"])
        self.assertEqual(safe["cards"][0]["cosine"], 2)

    def test_public_project_identifier_only_allowed_in_provider_fields(self):
        import os
        import secrets
        from unittest.mock import patch
        from tests.check_masking import check_private_data

        public, secret = secrets.token_urlsafe(), secrets.token_urlsafe()
        with patch.dict(os.environ, LANGFUSE_PUBLIC_KEY=public, LANGFUSE_SECRET_KEY=secret):
            row = {"project_id": public, "metadata": {"scope.attributes.public_key": public}}
            check_private_data(row)
            for extra in ({"input": public}, {"output": secret}, {"project_id": secret},
                          {"metadata": {"scope.attributes.public_key": secret}},
                          {"metadata": {"feedback.comment": public}},
                          {"output": "fixture@example.org"}):
                with self.assertRaises(ValueError):
                    check_private_data({**row, **extra})
