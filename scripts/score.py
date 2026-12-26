"""Score one or more eval runs against the answer key.

    python scripts/score.py evals/cases.jsonl runs/model-a.jsonl runs/model-b.jsonl

Each run file has one answer per line: {"id", "markdown", "files", "refs": {...}, "cost", "seconds"}.
Three checks per answer:
  1. right_file  (exact match): did the answer cite at least one of the files in the key?
  2. refs_ok     (rule check):  do all of its code references point at real lines, with no fixing needed?
  3. judge       (model judge): does it state the main point correctly, with no wrong claim?
Judge verdicts are cached in judge-cache.jsonl (in the folder you run it from), so re-scoring never pays twice.
"""
import json, os, sys, hashlib
from openai import OpenAI

JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "zai-org/GLM-5.3")  # a different family from both models under test
JUDGE_EFFORT = "low"  # with default effort GLM-5.3 sometimes reasons until max_tokens and returns nothing
client = OpenAI(base_url="https://api.tokenfactory.nebius.com/v1/", api_key=os.environ["NEBIUS_API_KEY"])
CACHE = os.environ.get("JUDGE_CACHE", "judge-cache.jsonl")

JUDGE_PROMPT = """You are grading an answer to a question about a code repository.

Question: {question}

Answer key (written by someone who read the code):
Main point (must be right): {main}
Other points (nice to have): {others}
Known wrong claims (an answer that makes one of these fails): {wrong}

The answer to grade:
<answer>
{answer}
</answer>

Grade only correctness against the key, not style or length.
- PASS: the main point is stated correctly and nothing in the answer contradicts the key.
- FAIL: the main point is missing or wrong, or the answer contains a known wrong claim or another clear factual error.
Reply with JSON only: {{"verdict": "PASS" or "FAIL", "others_covered": <number of other points covered>, "reason": "<one short sentence>"}}"""


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def cached_judge():
    seen = {}
    if os.path.exists(CACHE):
        for row in load(CACHE):
            seen[row["key"]] = row["result"]
    return seen


def judge(case, answer, cache):
    facts = case["expect"]["facts"]
    prompt = JUDGE_PROMPT.format(
        question=case["question"], main=facts[0],
        others="; ".join(facts[1:]) or "none", wrong="; ".join(case["expect"].get("wrong", [])) or "none",
        answer=answer["markdown"][:12000],
    )
    key = hashlib.sha256((JUDGE_MODEL + JUDGE_EFFORT + prompt).encode()).hexdigest()
    if key in cache:
        return cache[key]
    result = None
    for attempt in range(3):  # an empty or broken reply is retried, never cached
        try:
            reply = client.chat.completions.create(
                model=JUDGE_MODEL, temperature=0, max_tokens=4000, reasoning_effort=JUDGE_EFFORT,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            text = reply.choices[0].message.content or ""
            result = json.loads(text[text.find("{"): text.rfind("}") + 1])
            break
        except Exception as error:  # noqa: BLE001  (overloaded server, empty reply, bad JSON)
            print(f"   judge retry {attempt + 1} for {case['id']}: {str(error)[:80]}")
    if result is None:
        return {"verdict": "ERROR", "reason": "judge gave no usable reply after 3 tries"}
    result["verdict"] = str(result.get("verdict", "FAIL")).upper()
    cache[key] = result
    with open(CACHE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"key": key, "case": case["id"], "result": result}) + "\n")
    return result


def score(cases, run, cache):
    rows = []
    for a in run:
        case = cases[a["id"]]
        cited = set(a.get("files", [])) | {f for f in case["expect"].get("files", []) if f in a["markdown"]}
        r = a.get("refs", {})
        j = judge(case, a, cache)
        rows.append({
            "id": a["id"], "kind": case["kind"],
            # no "files" in the key (answers that don't point to a source) means there's nothing to match
            "right_file": not case["expect"].get("files") or any(f in cited for f in case["expect"]["files"]),
            "refs_ok": r.get("total", 0) > 0 and r.get("missing", 0) == 0 and r.get("corrected", 0) == 0,
            "judge": j["verdict"] == "PASS", "why": j.get("reason", ""),
            "cost": a.get("cost", 0), "seconds": a.get("seconds", 0),
        })
    return rows


if __name__ == "__main__":
    cases = {c["id"]: c for c in load(sys.argv[1])}
    cache = cached_judge()
    for path in sys.argv[2:]:
        rows = score(cases, load(path), cache)
        n = len(rows)
        out = path.replace(".jsonl", ".scores.json")
        json.dump(rows, open(out, "w", encoding="utf-8"), indent=1)
        print(f"\n{os.path.basename(path)}  ({n} answers)")
        for check in ("right_file", "refs_ok", "judge"):
            print(f"  {check:<11} {sum(r[check] for r in rows):>2}/{n}")
        print(f"  all three   {sum(r['right_file'] and r['refs_ok'] and r['judge'] for r in rows):>2}/{n}")
        print(f"  cost ${sum(r['cost'] for r in rows):.3f}   median {sorted(r['seconds'] for r in rows)[n // 2]:.0f}s per answer")
        for r in rows:
            if not (r["right_file"] and r["refs_ok"] and r["judge"]):
                flags = " ".join(k for k in ("right_file", "refs_ok", "judge") if not r[k])
                print(f"   x {r['id']:<9} {flags:<26} {r['why']}")
