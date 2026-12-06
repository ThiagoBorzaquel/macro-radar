import unittest
from unittest.mock import patch

from scripts import update


class CollectDataTests(unittest.TestCase):
    @patch("scripts.update.feed")
    @patch("scripts.update.bcb")
    @patch("scripts.update.quote")
    def test_reports_partial_source_failures(self, quote, bcb, feed):
        quote.side_effect = lambda spec: (
            None if spec == update.QUOTES[0] else {
                "sym": spec[0], "name": spec[1], "region": spec[2], "group": spec[3],
                "price": 1, "prev": 1, "chg": 0, "pct": 0, "spark": [],
            }
        )
        bcb.side_effect = lambda spec: (
            None if spec == update.BCB[0] else {"name": spec[1], "value": 1, "date": "01/01/2026"}
        )
        feed.side_effect = lambda spec: None if spec == update.FEEDS[0] else []

        data = update.collect_data()

        yahoo = next(source for source in data["sources"] if source["name"] == "Yahoo Finance")
        central_bank = next(
            source for source in data["sources"]
            if source["name"] == "Banco Central do Brasil (SGS)"
        )
        first_feed = next(
            source for source in data["sources"] if source["name"] == update.FEEDS[0][1]
        )
        self.assertEqual(yahoo["status"], "degraded")
        self.assertEqual(yahoo["failed_items"], [update.QUOTES[0][0]])
        self.assertEqual(central_bank["status"], "degraded")
        self.assertEqual(first_feed["status"], "error")
        self.assertEqual(data["news"], [])


if __name__ == "__main__":
    unittest.main()
