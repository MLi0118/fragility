"""Independent accounting checks on archived trials, without model or verifier."""
import json
from pathlib import Path
import unittest

RUN = Path(__file__).parent/"runs/phase3b"


def load(name):
    return json.loads((RUN/name).read_text())


@unittest.skipUnless((RUN/"results.json").exists(),"requires completed Phase 3B")
class Records(unittest.TestCase):
    def test_denominators(self):
        results = load("results.json")
        trials = load("trials.json")
        self.assertEqual([r["problem_id"] for r in trials],
                         [r["problem_id"] for r in load("protocol.json")["rows"]])
        all_keys = []
        for r in trials:
            all_keys.append(r["initial"]["key"])
            if r["initial"]["status"]=="solved":
                self.assertEqual(r["actions"],{})
                self.assertIsNone(r["delay"])
                continue
            all_keys.append(r["delay"]["key"])
            for method,traces in r["actions"].items():
                self.assertEqual(len(traces),4)
                self.assertEqual([t["key"] for t in traces],
                    [f'3b/{r["problem_id"]}/{method}/{i}' for i in range(4)])
                all_keys.extend(t["key"] for t in traces)
        self.assertEqual(len(set(all_keys)),len(all_keys))
        self.assertEqual(len(all_keys),results["draws"])

    def test_raw_replay(self):
        trials = load("trials.json")
        results = load("results.json")
        for strategy in ("restart","primary","continue","top","nested"):
            solves = cost = 0
            for r in trials:
                first = r["initial"]
                draws = [first]*4
                if first["status"]!="solved":
                    actions = r["actions"]
                    name = strategy
                    if strategy=="primary":
                        name = next(m for m in ("continue","nested","top","restart") if m in actions)
                    draws += actions.get(name,actions["restart"])
                for d in draws:
                    f = d["key"]+".json"
                    raw = load("raw/"+f)
                    verdict = load("verified/"+f)
                    solves += verdict["status"]=="solved"
                    cost += raw["prompt_tokens"]+len(raw["token_ids"])
            self.assertEqual(solves,results["full"][strategy]["solves"])
            self.assertEqual(cost,results["full"][strategy]["tokens"])
