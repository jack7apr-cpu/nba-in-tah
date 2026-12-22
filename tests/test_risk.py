"""risk.targets: which (vantage day, game day) pairs the model is fitted and tested on."""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine"))
import nbadata as N, risk as R  # noqa: E402

# week 6 (23-29 Nov 2026): two games already played, one still to come
PLAYED, FUTURE = ["2026-11-23", "2026-11-25"], "2026-11-27"


def league(root):
    def write(name, obj):
        path = os.path.join(root, "2026", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(obj, f)

    def rows(dates, stats):
        return [{"player_id": "1", "date": d, "team": "AAA", "stats": stats} for d in dates]

    write("league.json", {"scoring_settings": {"pts": 0.5}})
    write("rosters.json", [])
    write("users.json", [])
    write("projections/week_06.json", rows(PLAYED + [FUTURE], {"pts": 20, "sp": 1800}))
    write("stats/week_06.json", rows(PLAYED, {"pts": 22, "min": 30}))
    return N.League(data=root)


class Targets(unittest.TestCase):
    def test_later_weeks_are_used_and_unplayed_games_are_not(self):
        with tempfile.TemporaryDirectory() as root:
            pairs = R.targets(league(root), (6,))
        first, second = PLAYED
        self.assertEqual(pairs, [("1", first, first, "AAA"), ("1", first, second, "AAA"), ("1", second, second, "AAA")])


if __name__ == "__main__":
    unittest.main()
