from tests.test_draft import answer, terra
from tests.test_routing import DraftCase


class Policy(DraftCase):
    def test_old_pricing_conflicts_and_missing_billing_are_private_even_with_card_matches(self):
        for kind, question in [
            ("old_price", "Can I keep my old Growth price?"),
            ("unconfirmed_billing", "Can I pay by cheque?"),
            ("disputed", "What happens when the guides conflict?"),
            ("unsupported", "Can I export into an unsupported format?"),
        ]:
            with self.subTest(kind=kind):
                self.kb({"label": "kb", "query": question})
                self.responses(terra(answer("Do not show this.", "C-1", "Card 1", kind, "Unconfirmed.")))
                result = self.draft(question).json()
                self.assertNotIn("reply", result)
                self.assertEqual(result["issues"][0]["confidence"], "Not sure")
                self.assertTrue(result["issues"][0]["private_reason"])
                self.assertNotIn("Do not show", str(result))

    def test_policy_requires_confirmed_evidence_even_when_terra_tries_a_card(self):
        self.kb({"label": "kb", "query": "pay by cheque"})
        self.responses(terra(answer("Cheques are accepted.", "C-1", "Card 1")))
        result = self.draft("Can I pay by cheque?").json()
        self.assertNotIn("reply", result)
        self.assertEqual(result["issues"][0]["confidence"], "Not sure")
        self.assertIn("confirmed", result["issues"][0]["private_reason"])

    def test_a_price_cannot_be_supported_just_by_a_product_card(self):
        self.kb({"label": "kb", "query": "new Growth price"})
        self.responses(terra(answer("Growth costs $99.", "C-1", "Card 1", "product")))
        result = self.draft("How much is a new Growth subscription?").json()
        self.assertNotIn("reply", result)
        self.assertEqual(result["issues"][0]["confidence"], "Not sure")
