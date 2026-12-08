"""fetch_raw must not leave finished weeks missing or stuck half-saved. No network: get() is replaced."""
import json, os, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine"))
import fetch_raw as F


def run(data, week, label):
    def get(url):
        if url.endswith("/state/nba"):
            return {"season": "2026", "week": week}
        if "/matchups/" in url:
            return [{"points": label}]
        if "/stats/" in url or "/projections/" in url:
            return [label]
        return {}
    with mock.patch.object(F, "get", get), mock.patch.object(sys, "argv", ["fetch_raw.py", "--data", data]), mock.patch("builtins.print"):
        F.main()


def read(data, kind, w):
    with open(f"{data}/2026/{kind}/week_{w:02d}.json") as f:
        return json.load(f)


class FetchRawTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, kind, w, obj):
        F.put(f"{self.d}/2026/{kind}/week_{w:02d}.json", obj)

    def test_skipped_weeks_are_filled(self):
        run(self.d, 8, 1)
        for w in range(1, 9):
            self.assertEqual(read(self.d, "stats", w), [1])
            self.assertEqual(read(self.d, "projections", w), [1])

    def test_week_saved_while_live_is_refreshed_once_finished(self):
        run(self.d, 5, 1)       # week 5 saved part-way through (non-zero, but not final)
        run(self.d, 8, 2)       # next run is three weeks later
        self.assertEqual(read(self.d, "stats", 5), [2])
        self.assertEqual(read(self.d, "matchups", 5), [{"points": 2}])

    def test_settled_week_is_not_overwritten(self):
        run(self.d, 8, 1)
        run(self.d, 9, 2)
        self.assertEqual(read(self.d, "matchups", 5), [{"points": 1}])
        self.assertEqual(read(self.d, "stats", 5), [1])

    def test_existing_scored_matchups_are_kept_but_all_zero_ones_replaced(self):
        self.write("matchups", 3, [{"points": 270}])   # saved before this fix, has real scores
        self.write("matchups", 5, [{"points": 0}])     # saved before this fix, never scored
        run(self.d, 8, 2)
        self.assertEqual(read(self.d, "matchups", 3), [{"points": 270}])
        self.assertEqual(read(self.d, "matchups", 5), [{"points": 2}])


if __name__ == "__main__":
    unittest.main()
