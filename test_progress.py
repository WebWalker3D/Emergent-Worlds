"""Offline tests for choice-driven development, using no model or saved game."""
from collections import Counter
from copy import deepcopy
import json
import random
import unittest

import progress
import society


def settlement():
    world, people = society.genesis()
    progress.begin(world, people, [])
    return world, people


def decisions(people, action="rest"):
    return {p["id"]: {"action": action} for p in people}


def coordinated(world, people):
    """Assign volunteers to useful work from their actual offered actions.

    Keep jobs rotating and leave some labor for food and materials. The test
    never injects discoveries, supplies or time into the simulated settlement.
    """
    civ = world["civ"]
    quotas = {
        "launch": 1, "assemble": 6, "apply": 7,
        "restore": 9 if civ["pollution"] >= 25 else 0,
        "food": 20, "log": 8, "mine": 8,
        "smelt": 7, "generate": 7, "fabricate": 6,
        "explore": 9, "study": 17,
    }
    order = people.copy()
    random.Random(world["tick"]).shuffle(order)
    result = decisions(people)
    for p in order:
        choices = society.options(world, people, p)
        for task, count in quotas.items():
            if not count:
                continue
            if task == "food":
                key = "fish" if "fish" in choices else "harvest"
            else:
                key = task
            if key in choices:
                result[p["id"]]["action"] = key
                quotas[task] -= 1
                break
    return result


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.world, self.people = settlement()

    def test_passage_of_time_does_not_unlock_technology(self):
        w, people = self.world, self.people
        original = deepcopy(w["civ"]["known"])
        for _ in range(28):
            society.resolve(w, people, decisions(people))
        self.assertEqual(w["day"], 8)
        self.assertEqual(w["civ"]["era"], 0)
        self.assertEqual(w["civ"]["flights"], 0)
        self.assertEqual(w["civ"]["known"], original)

    def test_old_turn_can_replay_or_enable_workshops_at_commit(self):
        w, residents = society.genesis()
        old, prior = deepcopy((w, residents))
        d = decisions(residents)
        old_ledger, new_ledger = {}, {}
        society.resolve(old, prior, d, old_ledger)
        society.resolve(w, residents, d, new_ledger, enable=True)
        self.assertEqual(new_ledger, old_ledger)
        self.assertNotIn("civ", old)
        self.assertEqual(w.pop("civ")["since"], old["tick"])
        self.assertEqual(w, old)
        for p in residents:
            self.assertEqual(p.pop("expertise"), [0, 0, 0])
        self.assertEqual(residents, prior)

    def test_theory_requires_prototypes_and_competing_teams_share_one_budget(self):
        w, people = self.world, self.people
        w.update(wood=0, stone=0)
        for _ in range(5):
            turn = decisions(people)
            for p in people:
                options = society.options(w, people, p)
                self.assertNotIn("apply", options)
                if "study" in options:
                    turn[p["id"]]["action"] = "study"
            society.resolve(w, people, turn)
        c = w["civ"]
        self.assertTrue(c["research"])
        self.assertFalse(c["known"])
        self.assertEqual(c["era"], 0)
        self.assertTrue(all(work == 0 for _, work in c["research"].values()))
        # Enough for exactly one prototype contribution, even though every
        # team sees the same available wood and stone when deciding.
        w.update(wood=1, stone=1)
        turn = decisions(people)
        for p in people:
            if "apply" in society.options(w, people, p):
                turn[p["id"]]["action"] = "apply"
        self.assertGreater(sum(d["action"] == "apply" for d in turn.values()), 1)
        audit = {}
        society.resolve(w, people, turn, audit)
        self.assertEqual((w["wood"], w["stone"]), (0, 0))
        self.assertEqual(sum("wood" in a["changes"] for a in audit.values()), 1)
        self.assertEqual(sum(work for _, work in c["research"].values()), 1)

    def test_no_early_launch(self):
        w, people = self.world, self.people
        before = deepcopy((w, people))
        for p in people:
            options = society.options(w, people, p)
            self.assertNotIn("launch", options)
            self.assertNotIn("assemble", options)
        d = decisions(people)
        d[1]["action"] = "launch"
        with self.assertRaises(ValueError):
            society.resolve(w, people, d)
        self.assertEqual((w, people), before)

    def test_checkpoint_replays_accepted_choices_and_ledger(self):
        w, people = self.world, self.people
        for _ in range(4):
            d = coordinated(w, people)
            saved, residents = json.loads(json.dumps([w, people]))
            ledger, replay = {}, {}
            expected = society.resolve(w, people, d, ledger)
            actual = society.resolve(saved, residents, dict(reversed(list(d.items()))), replay)
            self.assertEqual(ledger, replay)
            self.assertEqual(expected, actual)
            self.assertEqual((w, people), (saved, residents))

    def test_progression_to_space(self):
        w, people = self.world, self.people
        counts = Counter()
        eras = {w["civ"]["era"]}
        for _ in range(350):
            choices = coordinated(w, people)
            counts.update(d["action"] for d in choices.values())
            if any(d["action"] == "launch" for d in choices.values()):
                self.check_competing_launches(*deepcopy((w, people)))
            society.resolve(w, people, choices)
            c = w["civ"]
            eras.add(c["era"])
            for era in range(c["era"]):
                adopted = [k for k in c["known"] if progress.CATALOG[k]["era"] == era]
                self.assertGreaterEqual(len(adopted), 3 if era == 5 else 2)
            for key, info in c["known"].items():
                item = progress.CATALOG[key]
                self.assertEqual(c["research"][key], [item["theory"], item["trials"]])
                self.assertIn(info["pid"], choices)
                self.assertLessEqual(info["tick"], w["tick"])
            self.assertTrue(0 <= c["pollution"] <= 100)
            self.assertTrue(all(c[k] >= 0 for k in ("power", "parts", "pads", "metal")))
            self.assertGreaterEqual(min(w["wood"], w["stone"], w["food"]), 0)
            self.assertTrue(all(0 <= p["energy"] <= 100 for p in people))
            if c["flights"]:
                break
        self.assertEqual(eras, set(range(7)))
        self.assertTrue({"study", "explore", "apply", "smelt", "generate",
                         "fabricate", "assemble", "launch"} <= counts.keys())
        self.assertGreater(w["civ"]["flights"], 0)
        self.assertEqual([m["era"] for m in c["milestones"]], list(range(1, 7)))
        # Compare the first satellite's effect with the same storm and
        # resources in a settlement without orbital weather forecasting.
        storm = deepcopy(w)
        storm["weather"] = "Storm"
        baseline = {"Orchards": 20, "Harbor": 20}
        forecast = baseline.copy()
        progress.yields(storm, forecast)
        storm["civ"]["flights"] = 0
        progress.yields(storm, baseline)
        for site in baseline:
            self.assertGreater(forecast[site], baseline[site])

    def check_competing_launches(self, w, people):
        # Branch off the same genuine prelaunch world. Multiple crews try to
        # launch, but the town has only one completed ship.
        turn = decisions(people)
        crews = [p for p in people if "launch" in society.options(w, people, p)]
        self.assertGreater(len(crews), 1)
        for p in crews:
            turn[p["id"]]["action"] = "launch"
        audit = {}
        society.resolve(w, people, turn, audit)
        c = w["civ"]
        pilot = c["last_flight"]["pid"]
        self.assertEqual([pid for pid, a in audit.items() if "pads" in a["changes"]], [pilot])
        self.assertEqual(c["last_flight"]["tick"], w["tick"])
        self.assertEqual(c["pads"], 0 if c["last_flight"]["success"] else 6)
        self.assertEqual(c["flights"], int(c["last_flight"]["success"]))


if __name__ == "__main__":
    unittest.main()
