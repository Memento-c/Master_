import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import predictor as pp  # noqa: E402


def make(**kw):
    base = dict(number=1, home="H", away="A",
                odds={"1": 2.0, "X": 4.0, "2": 3.5},
                public={"1": 50, "X": 20, "2": 30})
    base.update(kw)
    return pp.Match(**base)


class PredictorTests(unittest.TestCase):
    def test_fair_probabilities_sum_to_one(self):
        p = pp.fair_probabilities({"1": 1.9, "X": 4.2, "2": 3.6})
        self.assertAlmostEqual(sum(p.values()), 1.0)

    def test_neutral_match_keeps_market(self):
        m = make()
        pp.adjust(m)
        for s in pp.SIGNS:
            self.assertAlmostEqual(m.prob[s], m.market[s])

    def test_back_to_back_hurts_that_team(self):
        fresh, tired = make(), make(home_back_to_back=True)
        pp.adjust(fresh)
        pp.adjust(tired)
        self.assertLess(tired.prob["1"], fresh.prob["1"])
        self.assertAlmostEqual(sum(tired.prob.values()), 1.0)

    def test_injuries_and_form(self):
        m = make(away_injuries=3, home_form=9, away_form=2)
        pp.adjust(m)
        self.assertGreater(m.prob["1"], m.market["1"])

    def test_system_respects_row_budget(self):
        matches = [make(number=i) for i in range(1, 9)]
        for m in matches:
            pp.adjust(m)
        for budget in (1, 12, 36, 96):
            system = pp.build_system(matches, budget, 0.35)
            self.assertLessEqual(system["rows"], budget)
            self.assertTrue(all(1 <= len(v) <= 3 for v in system["picks"].values()))

    def test_bigger_budget_never_hurts(self):
        matches = [make(number=i) for i in range(1, 9)]
        for m in matches:
            pp.adjust(m)
        hits = [pp.build_system(matches, b, 0.0)["hit_chance"] for b in (96, 144, 166, 192)]
        self.assertEqual(hits, sorted(hits))
        # 192 rows fit the budget and beat the old greedy result of 144.
        self.assertGreater(pp.build_system(matches, 192, 0.0)["rows"], 144)

    def test_zero_gamble_spikes_favourites(self):
        matches = [make(number=i) for i in range(1, 9)]
        for m in matches:
            pp.adjust(m)
        system = pp.build_system(matches, 1, 0.0)
        self.assertTrue(all(v == ["1"] for v in system["picks"].values()))

    def test_example_round_runs(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "example_round.json")
        self.assertEqual(pp.main([path]), 0)


if __name__ == "__main__":
    unittest.main()
