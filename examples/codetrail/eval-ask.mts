// Runs Codetrail's Ask on every case in a JSONL file and saves one answer per line, in the format score.py reads.
// Copy this file into a Codetrail checkout (https://github.com/Studio1-OSS/Codetrail) as scripts/eval-ask.mts.
// The model and database come from the environment, so one run = one model, on a fresh database:
//   NEBIUS_MODEL=deepseek-ai/DeepSeek-V4.1-Flash-1017 DATABASE_URL=file:runs/deepseek-1.db //     npx tsx scripts/eval-ask.mts cases.jsonl runs/deepseek-1.jsonl
import "dotenv/config";
import fs from "node:fs";
import { parseRepoInput } from "../src/lib/ref";
import { getAtlas, prepare } from "../src/server/trail/service";
import { getAnswer } from "../src/server/trail/ask";
import { answerToMarkdown, answerFiles } from "../src/lib/answer-md";
import { env } from "../src/env";

const [casesPath, outPath] = process.argv.slice(2);
const only = process.env.EVAL_ONLY?.split(",").filter(Boolean);
const cases = fs.readFileSync(casesPath, "utf8").split("\n").filter((l) => l.trim()).map((l) => JSON.parse(l));
const done = new Set(fs.existsSync(outPath) ? fs.readFileSync(outPath, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l).id) : []);

for (const c of cases) {
  if (only && !only.includes(c.id)) continue;
  if (done.has(c.id)) continue; // resume after a failure without paying twice
  const ref = parseRepoInput(c.repo);
  if (!ref) throw new Error(`bad repo ${c.repo}`);
  const started = Date.now();
  try {
    const p = await prepare(ref);
    const { atlas } = await getAtlas(p, "eval");
    if (process.env.EVAL_ATLAS_ONLY) { console.log(`${c.repo} atlas ready`); continue; }
    const { answer, fromCache } = await getAnswer(p, atlas, c.question, "eval");
    const at = { owner: p.info.owner, repo: p.info.repo, sha: p.info.sha };
    const refs = Object.entries(answer.checks.refs);
    const row = {
      id: c.id,
      model: env.NEBIUS_MODEL,
      repo: `${at.owner}/${at.repo}@${at.sha}`,
      question: c.question,
      fromCache,
      markdown: answerToMarkdown(answer, at),
      files: answerFiles(answer),
      refs: { total: refs.length, ok: refs.filter(([, r]) => r && !r.corrected).length, corrected: refs.filter(([, r]) => r?.corrected).length, missing: refs.filter(([, r]) => !r).length },
      cost: answer.calls.reduce((s, k) => s + (k.cost ?? 0), 0),
      usage: answer.calls.map((k) => k.usage),
      seconds: (Date.now() - started) / 1000,
      raw: answer.text,
    };
    fs.appendFileSync(outPath, JSON.stringify(row) + "\n");
    console.log(`${c.id} ${fromCache ? "(cached!)" : ""} $${row.cost.toFixed(4)} ${row.seconds.toFixed(0)}s refs ${row.refs.ok}/${row.refs.total} files ${row.files.join(", ")}`);
  } catch (error) {
    console.log(`${c.id} FAILED: ${(error as Error).stack?.split("\n").slice(0, 4).join(" / ")}`);
  }
}
