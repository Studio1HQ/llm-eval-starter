# LLM Eval Starter

**Test your LLM app with about 30 questions before you switch models, change a prompt or fine-tune.**
Three files, no framework. Works with any app and any language.

| File | What it does |
| --- | --- |
| [`evals/DRAFT_EVAL_QUESTIONS.md`](evals/DRAFT_EVAL_QUESTIONS.md) | Give it to Claude Code or any coding agent in your repo. It drafts your eval questions, each with proof from your code or docs. You review every one. |
| [`scripts/score.py`](scripts/score.py) | Marks every answer three ways: right source, a rule check, and an LLM judge. |
| [`scripts/compare.py`](scripts/compare.py) | Puts two models (or two prompts) side by side across runs, and shows which differences are real. |

## Use it in 4 steps

**1. Get your questions.** Open your repo in a coding agent and say:

> Follow `evals/DRAFT_EVAL_QUESTIONS.md` and draft an eval set for this app.

It writes `evals/cases.jsonl`. Check every answer key against your code before you use it. Or write the cases yourself
in the same format:

```json
{"id": "q-01", "kind": "common", "question": "what a user would ask", "expect": {"facts": ["the main point that must be right"], "wrong": ["a likely wrong answer"]}}
```

**2. Run your app on every question** and save one answer per line (this part depends on your app):

```json
{"id": "q-01", "markdown": "your app's answer", "refs": {"total": 1, "missing": 0, "corrected": 0}, "cost": 0.001, "seconds": 2.4}
```

**3. Mark the answers:**

```bash
pip install openai
export NEBIUS_API_KEY=...        # get one at https://tokenfactory.nebius.com
python scripts/score.py evals/cases.jsonl runs/model-a-1.jsonl runs/model-b-1.jsonl
```

**4. Compare two models**, after running each at least twice:

```bash
python scripts/compare.py runs/model-a-1.scores.json,runs/model-a-2.scores.json runs/model-b-1.scores.json,runs/model-b-2.scores.json
```

That's it. The rest of this page is detail.

---

## The case format

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Unique name for the case |
| `kind` | yes | `common`, `tricky`, `out-of-scope` or `past-failure` |
| `question` | yes | The exact input a user would send |
| `expect.facts` | yes | `facts[0]` is the main point and must be right; later facts are nice to have |
| `expect.wrong` | no | Claims that fail the answer straight away |
| `expect.files` | no | Where a correct answer must point (a file, a document, a tool, a category) |

A good first set: about half common questions, a third tricky ones, a few the app should decline, and every input your
app has got wrong before.

## The answer format

One JSON object per line, per run:

| Field | Meaning |
| --- | --- |
| `id` | Matches a case |
| `markdown` | The answer text the judge reads |
| `files` | Optional: sources the answer cited, checked against `expect.files` |
| `refs` | Your rule check, as `{"total", "missing", "corrected"}`. Use any rule that fits your app (valid JSON, a required field, a length limit). Report `{"total": 1, "missing": 0, "corrected": 0}` when it passes |
| `cost`, `seconds` | Optional: shown in the summary |

## The three checks

- **Right source** (exact match): the answer points where `expect.files` says. Skipped when a case has no `files`.
- **Rule check**: from your `refs` field.
- **LLM judge**: `zai-org/GLM-5.3` on Nebius Token Factory, temperature 0, `reasoning_effort="low"`, PASS or FAIL
  against your key. Change the model with `JUDGE_MODEL`. Use a judge from a different family than the models you
  test, and check it on a few answers you mark by hand before you trust it. Verdicts are cached in
  `judge-cache.jsonl`, so re-scoring never pays twice.

---

## Worked example: Codetrail on two models

[`examples/codetrail/`](examples/codetrail/) is a complete run of this kit on
[Codetrail](https://github.com/Studio1-OSS/Codetrail)'s Ask feature (questions about a code repo), comparing
DeepSeek V4.1 Flash with Kimi K3.1 Pro. It has the 30 cases, the runner, and every raw answer and score.

| | DeepSeek V4.1 Flash | Kimi K3.1 Pro |
| --- | --- | --- |
| Passed in both runs | 23 / 30 | 23 / 30 |
| Cost per run of 30 | $0.12 | $1.14 |

Same score at about 9.5× the cost. The one question both models failed in every run was caused by the app, not the
model: Codetrail skips `build/` folders, so the model never saw the file. With that folder included, both answered
correctly.

## License

MIT
