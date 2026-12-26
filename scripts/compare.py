"""Compare two models case by case, across repeated runs.

    python scripts/compare.py runs/model-a-1.scores.json,runs/model-a-2.scores.json runs/model-b-1.scores.json,runs/model-b-2.scores.json

A case "passes" when all three checks pass. A case is stable when it gives the same result in every run.
Only differences on stable cases are worth trusting; flips are noise at this size.
"""
import json, sys


def runs(arg):
    return [{r["id"]: r for r in json.load(open(p, encoding="utf-8"))} for p in arg.split(",")]


def ok(r):
    return r["right_file"] and r["refs_ok"] and r["judge"]


a_name, b_name = (s.split(",")[0].split("/")[-1].split("-")[0] for s in sys.argv[1:3])
A, B = runs(sys.argv[1]), runs(sys.argv[2])
ids = sorted(A[0])

def summary(name, R):
    per_run = [sum(ok(r) for r in run.values()) for run in R]
    stable_pass = sum(all(ok(run[i]) for run in R) for i in ids)
    flips = [i for i in ids if len({ok(run[i]) for run in R}) > 1]
    cost = sum(sum(r["cost"] for r in run.values()) for run in R) / len(R)
    print(f"{name:<9} all-three per run {per_run}   passed every run {stable_pass}/{len(ids)}   flips {len(flips)} {flips}   avg cost/run ${cost:.3f}")

summary(a_name, A)
summary(b_name, B)

only_a = [i for i in ids if all(ok(r[i]) for r in A) and not any(ok(r[i]) for r in B)]
only_b = [i for i in ids if all(ok(r[i]) for r in B) and not any(ok(r[i]) for r in A)]
both_fail = [i for i in ids if not any(ok(r[i]) for r in A + B)]
print(f"\nstable wins: {a_name} only {only_a or 'none'}   {b_name} only {only_b or 'none'}")
print(f"failed by both models in every run: {both_fail or 'none'}  <- look at the app, not the model")
