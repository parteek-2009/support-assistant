import unittest

from server.checks import check


FACTS = {"price": "Growth costs $129 (previously $99)."}
CARDS = {"C-1": "This plan includes 5 seats."}


def sentence(text, source="C-1", quote="5 seats"):
    return {"text": text, "citations": [{"id": source, "quote": quote}] if source else []}


class Checks(unittest.TestCase):
    def test_references_are_limited_to_supplied_cards_and_facts(self):
        for source, quote, allowed in [("C-1", "5 seats", True), ("price", "$129", True),
                                       ("C-2", "5 seats", False)]:
            with self.subTest(source=source):
                results = check([sentence("A supported claim.", source, quote)], CARDS, FACTS)
                self.assertEqual(results["sources"] is None, allowed)

    def test_quote_must_match_its_specific_source_even_when_the_reply_paraphrases(self):
        for quote in ("5 seats", "five seats", "5 Seats", "$129", "", " "):
            with self.subTest(quote=quote):
                draft = [sentence("You get five seats.", quote=quote)]
                self.assertEqual(check(draft, CARDS, FACTS)["quotes"] is None, quote == "5 seats")

    def test_promises_including_contractions_and_negations(self):
        banned = [
            "GUARANTEED!", "Fixed by tomorrow.", "Back up by Friday", "Resolved by 5 pm",
            "It’ll be refunded within ten days", "We'll refund that", "You'll receive a refund",
            "Refund back within 48 hours", "I promise", "We guarantee that",
            "You won't lose anything", "It will definitely work", "It will be fixed within 1 hour",
            "I’ll email you", "I'll get back to you", "You will not lose a file",
        ]
        for text in banned:
            self.assertTrue(check([sentence(text)], CARDS, FACTS)["promises"], text)
        for text in ("It is NOT guaranteed.", "A refund isn't guaranteed.",
                     "We cannot promise that.", "We will not refund automatically.",
                     "The bug was fixed by changing a setting."):
            self.assertIsNone(check([sentence(text)], CARDS, FACTS)["promises"], text)

    def test_dollars_must_appear_in_confirmed_rows_even_if_a_card_agrees(self):
        cards = {"C-1": "5 seats for $12"}
        for text, ok in [("$129 and $99", True), ("$129.00", True), ("$129.01", False),
                         ("$129 and $12", False), ("USD 120", False), ("1,000 dollars", False)]:
            self.assertEqual(check([sentence(text)], cards, FACTS)["amounts"] is None, ok, text)

    def test_each_answer_needs_evidence_but_neutral_clarifications_and_abstentions_do_not(self):
        question = sentence("Which plan are you asking about?", None)
        unsupported = sentence("You have a bonus.", None)
        for draft in ([], [question], [sentence("Five seats."), question]):
            self.assertEqual(check(draft, CARDS, FACTS),
                             dict(sources=None, quotes=None, promises=None, amounts=None, citations=None))
        for draft in ([unsupported], [sentence("Five seats."), unsupported],
                      [sentence("Your account is locked. Which plan?", None)]):
            self.assertTrue(check(draft, CARDS, FACTS)["citations"])

    def test_deadlines_negation_and_a_second_sentence_are_checked_independently(self):
        for text in ["It will be fixed by morning.", "Back up by spring.",
                     "It is not guaranteed, but we guarantee recovery."]:
            self.assertTrue(check([sentence(text)], CARDS, FACTS)["promises"], text)
        for text in ["Resolution cannot be guaranteed.", "There's no guaranteed date.",
                     "It won't be fixed by Friday."]:
            self.assertIsNone(check([sentence(text)], CARDS, FACTS)["promises"], text)

    def test_price_check_reads_whole_currency_expressions(self):
        for text in ("USD120", "120 US dollars", "120USD", "$129k", "$.75",
                     "$129,00", "$129.00.50", "$129xyz", "$129 and USD120"):
            with self.subTest(text=text):
                self.assertTrue(check([sentence(text)], CARDS, FACTS)["amounts"])
        for text in ("USD129", "129 US dollars", "129USD", "USD 129.00", "$129, monthly."):
            with self.subTest(text=text):
                self.assertIsNone(check([sentence(text)], CARDS, FACTS)["amounts"])
        thousands = {"rule": "Enterprise costs $129,000."}
        self.assertIsNone(check([sentence("$129k")], CARDS, thousands)["amounts"])

    def test_citations_are_per_sentence_not_per_paragraph(self):
        for text in ("Growth includes five seats. You also get unlimited storage.",
                     "Five seats! There is no storage limit.",
                     "Five seats? You also get an upgrade.",
                     "Growth has five seats.\nUnlimited storage is included."):
            with self.subTest(text=text):
                self.assertTrue(check([sentence(text)], CARDS, FACTS)["citations"])
        for text in ("The cost is $129.00 per month.", "See help.example.org for details.",
                     "Plans, e.g. Growth, have seat limits."):
            self.assertIsNone(check([sentence(text)], CARDS, FACTS)["citations"])
        self.assertIsNone(check([sentence("Five seats."), sentence("A second claim.")],
                                CARDS, FACTS)["citations"])

    def test_price_check_does_not_approve_partial_or_ambiguous_amounts(self):
        for text in ("120 U.S. dollars", "$129 000", "USD129 000", "$129.000", "$129,00 USD",
                     "129 000 dollars", "$129 plus $0.75"):
            with self.subTest(text=text):
                self.assertTrue(check([sentence(text)], CARDS, FACTS)["amounts"])
        self.assertIsNone(check([sentence("129 U.S. dollars per month.")], CARDS, FACTS)["amounts"])
