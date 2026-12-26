# Instruction file: draft an eval set for this app

Give this file to Claude Code, Cursor, Codex or any other coding agent, opened in the repository of the app you want to
test. Say: "Follow DRAFT_EVAL_QUESTIONS.md and draft an eval set for this app."

The agent drafts. A person decides. Nothing this file produces is an eval until someone has checked every answer key.

---

## Your job

You are drafting a small evaluation set (about 30 test cases) for the LLM-powered app in this repository. Each case is
something the app's users would really send it, plus what a correct response must contain, so a person can later check
whether a model, prompt or code change made the app better or worse.

You are writing a first draft for a person to review. Be accurate and honest about what you don't know. A case with a
wrong answer key is worse than no case at all.

## Step 1: Understand what the app does

Before you write anything:

1. Find the part of the app where an LLM produces output that users see or act on. Read the README and docs, then
   follow the code from the user's input to the model call and back.
2. Write down, in one or two sentences, the app's job ("answers questions about a repo", "sorts support tickets and
   drafts a reply", "turns a request into SQL"). If the app does several jobs, pick the one the user named; if they
   named none, pick the main one and say which you picked.
3. Note what the model receives (the prompt, any retrieved documents, tool results, files) and what shape its output
   has (free text, JSON, a label, code, a tool call).

Do not run the app, call any model, or change any code. Reading only.

## Step 2: Find real inputs before inventing any

Real questions beat invented ones. Look for them first, in this order, and note where each case came from:

- logs, saved conversations or traces in the repo (only if they contain no personal data; skip anything that does)
- issues, bug reports and discussions that show what users asked or what went wrong
- tests, fixtures and examples that show real inputs
- docs, FAQs and READMEs that show what users are expected to do

Only when those run out, write realistic inputs yourself, phrased the way a user would type them (short, informal,
sometimes vague), not the way the code is written. Mark these as `"source": "written"`.

## Step 3: Pick the mix

Aim for about 30 cases:

- **About half common:** the everyday requests the app gets most.
- **About a third tricky:** answers that need several parts of the system, unusual but valid inputs, missing or
  conflicting information, long or messy inputs.
- **A few out of scope:** requests the app should decline, say it can't do, or hand to a person. The correct response
  is "no" or "not supported", and a model eager to help will often get these wrong.
- **Past failures:** any input that a bug report, issue or the user says the app got wrong before. These are the most
  valuable cases; include every one you can find.

Spread the cases across different features and code paths. No two cases should test the same thing.

## Step 4: Write each case

One JSON object per line in `evals/cases.jsonl`:

```json
{"id": "short-unique-id", "kind": "common | tricky | out-of-scope | past-failure", "question": "the exact input a user would send", "expect": {"files": ["optional: where a correct answer must point"], "facts": ["the main point that must be right", "optional: other points that are nice to have"], "wrong": ["optional: a specific wrong claim that fails the answer"]}, "source": "where this input came from", "evidence": ["file:line or doc section that proves the answer key"]}
```

Rules for the answer key:

1. **`facts[0]` is the one thing that must be right.** Keep it to one short sentence. Put extra details in later facts.
2. **Every fact needs evidence.** Cite the exact place (a file and line range, a doc section, a test) that proves it.
   If you can't find proof, don't guess: set `"needs_review": true` and say what you're unsure about.
3. **`wrong` lists mistakes a model is likely to make,** such as the common assumption that turns out false in this
   code, or a feature that sounds plausible but doesn't exist. Leave it empty rather than inventing unlikely ones.
4. **`files` is optional.** Use it only when a correct answer must point to a specific source (a file, a document, a
   tool, a category). Leave it out for free-text answers that don't point anywhere.
5. **Describe what a correct response must contain, not its exact wording.** Two correct answers can be written
   differently; the key must accept both.
6. **Never describe behaviour you didn't verify in the code or docs,** even if it's what the app "should" do. If the
   code and the docs disagree, follow the code and add a note.

## Step 5: Hand it over for review

Write `evals/REVIEW.md` for the person who will check the set:

- one line on the app's job as you understood it, and which part of the app the cases test
- the mix you ended up with (how many of each kind) and where the inputs came from
- a table of every case: id, kind, the question, the main point (facts[0]), and its evidence
- a list of every case marked `needs_review`, with what you couldn't confirm
- anything you noticed that might make the app fail regardless of the model (for example, content the app never sends
  to the model), since these are worth testing too

End with this line, unchanged:

> These are drafts. Check every answer key against the code or docs before you use this set to compare anything.

## What not to do

- Don't copy questions from public benchmarks. They test someone else's app.
- Don't write cases only an expert would ask, or only easy ones.
- Don't write the answer key from what a model says the code does. Read the code.
- Don't include secrets, keys, or personal data in any case.
- Don't change, run, or deploy anything in the repository.
