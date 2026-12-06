import unittest
from unittest.mock import patch

from api import snapshot
from api.snapshot import _merge_last_good


class MergeLastGoodTests(unittest.TestCase):
    def test_retains_failed_items_and_news_feed_without_discarding_successful_updates(self):
        previous = {
            "updated": "2026-12-01T10:00:00+00:00",
            "quotes": [
                {"sym": "A", "price": 10},
                {"sym": "B", "price": 20},
            ],
            "macro": [{"name": "Selic", "value": 10}],
            "news": [
                {"title": "Old headline", "source": "BBC Business"},
            ],
            "sources": [
                {"name": "Yahoo Finance", "status": "ok", "available": 2},
                {"name": "BBC Business", "status": "ok", "available": 1},
            ],
        }
        current = {
            "updated": "2026-12-02T10:00:00+00:00",
            "quotes": [{"sym": "B", "price": 21}],
            "macro": [{"name": "Selic", "value": 11}],
            "news": [{"title": "New headline", "source": "CNBC Economy"}],
            "sources": [
                {
                    "name": "Yahoo Finance",
                    "status": "degraded",
                    "available": 1,
                    "failed_items": ["A"],
                },
                {
                    "name": "BBC Business",
                    "status": "error",
                    "available": 0,
                    "failed_items": ["BBC Business"],
                },
            ],
        }

        result = _merge_last_good(current, previous)

        self.assertEqual({q["sym"]: q["price"] for q in result["quotes"]}, {"A": 10, "B": 21})
        self.assertEqual([m["value"] for m in result["macro"]], [11])
        self.assertEqual(
            {n["title"] for n in result["news"]},
            {"Old headline", "New headline"},
        )
        self.assertEqual(result["updated"], previous["updated"])
        self.assertTrue(next(s for s in result["sources"] if s["name"] == "BBC Business")["stale"])

    def test_keeps_current_data_when_no_previous_source_data_exists(self):
        current = {
            "updated": "2026-12-02T10:00:00+00:00",
            "quotes": [{"sym": "B", "price": 21}],
            "macro": [],
            "news": [],
            "sources": [
                {
                    "name": "Yahoo Finance",
                    "status": "degraded",
                    "available": 1,
                    "failed_items": ["A"],
                },
            ],
        }

        result = _merge_last_good(current, None)

        self.assertEqual(result, current)


class SnapshotCacheTests(unittest.TestCase):
    def setUp(self):
        self.previous = snapshot._snapshot
        self.previous_at = snapshot._snapshot_at

    def tearDown(self):
        snapshot._snapshot = self.previous
        snapshot._snapshot_at = self.previous_at

    def test_returns_a_copy_of_the_fresh_process_cache(self):
        snapshot._snapshot = {
            "updated": "2026-12-02T10:00:00+00:00",
            "quotes": [{"sym": "A", "price": 10}],
            "macro": [],
            "news": [],
            "sources": [],
        }
        snapshot._snapshot_at = 9999999999

        with patch.object(snapshot, "collect_data") as collect:
            result = snapshot.get_snapshot()

        result["quotes"].clear()
        collect.assert_not_called()
        self.assertEqual(len(snapshot._snapshot["quotes"]), 1)

    def test_retains_stale_snapshot_when_refresh_raises(self):
        snapshot._snapshot = {
            "updated": "2026-12-02T10:00:00+00:00",
            "quotes": [{"sym": "A", "price": 10}],
            "macro": [],
            "news": [],
            "sources": [{"name": "Yahoo Finance", "status": "ok", "available": 1}],
        }
        snapshot._snapshot_at = 0

        with patch.object(snapshot, "collect_data", side_effect=RuntimeError("network failure")):
            result = snapshot.get_snapshot()

        self.assertEqual(result["quotes"], [{"sym": "A", "price": 10}])
        self.assertEqual(result["sources"][0]["status"], "error")
        self.assertTrue(result["sources"][0]["stale"])


if __name__ == "__main__":
    unittest.main()
