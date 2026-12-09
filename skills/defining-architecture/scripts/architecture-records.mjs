#!/usr/bin/env node
// Architecture records: drafts the change file of a defining-architecture run, proposes the relationships a
// baseline leaves out of each cycle, or says whether a later-stage run's change takes the light path.
// Changes files only through architecture-records/writer.mjs; never runs another program or uses the network.
import fs from 'node:fs';
import path from 'node:path';
import { ToolError, clean } from './architecture-delta/errors.mjs';
import { startDeadline, loadRepoModel, readOptional, runCli } from './architecture-delta/load.mjs';
import { resolveInside, isInside } from './architecture-delta/paths.mjs';
import { readJson, parseDeps, parseGap } from './architecture-delta/inputs.mjs';
import { findCycles, cyclesText } from './architecture-records/cycles.mjs';
import { exportJson } from './architecture-delta/report.mjs';
import { runCheck } from './architecture-delta/check.mjs';
import { changeFileProblems, isRealDate } from './architecture-delta/records.mjs';
import { parseArgs } from './architecture-records/args.mjs';
import { buildChange, canonical, EMPTY_EXPORT } from './architecture-records/change.mjs';
import { writeChange } from './architecture-records/writer.mjs';
import { lightVerdict, lightText } from './architecture-records/light.mjs';

// The known-gap entries of a loaded model folder, read as the delta `check` reads them.
function readGap(loaded) {
  const ids = loaded.model.elements.map((element) => element.id);
  return readOptional(loaded.repo, null, path.join(loaded.modelDir, 'known-gap.json'), '--gap', (data) => parseGap(data, ids)) ?? [];
}

// Spec, `change`: --before resolves inside --repo (otherwise `outside-repo`), exists, and is apart from the model folder.
function locateBefore(repo, modelDir, value) {
  const before = resolveInside(repo, value, '--before');
  if (!before.exists || !fs.statSync(before.path).isDirectory()) throw new ToolError('bad-input', '--before directory not found');
  if (isInside(before.path, modelDir) || isInside(modelDir, before.path)) {
    throw new ToolError('bad-input', '--before must not be, contain or lie inside the model folder');
  }
  return before.path;
}

// A change id, checked before it is used in any path: a bad one is `bad-input`.
function checkedId(id) {
  const nameProblems = changeFileProblems(`${id}.json`, {});
  if (nameProblems.length === 1 && nameProblems[0].endsWith(': -: not a valid file name here')) {
    throw new ToolError('bad-input', nameProblems);
  }
  return id;
}

// The change object of this run, built from the files as `change` builds it, with the existing change file (or null).
// Text flags left out default to the existing file's, so a rebuild compares only what the files decide.
async function buildRunChange(args, deadline) {
  const loaded = await loadRepoModel(args, deadline);
  const id = checkedId(`${args.date}-${args.name}`);
  const rel = `changes/${id}.json`;
  // The date is checked before `--compare` looks for the file, so a bad date is `bad-input`, never `missing`.
  if (!isRealDate(args.date)) throw new ToolError('bad-input', [`${clean(rel)}: date: not a real date`]);
  const existingPath = path.join(loaded.modelDir, 'changes', `${id}.json`);
  const existing = fs.existsSync(existingPath) ? readJson(existingPath, rel) : null;
  if (args.compare && existing === null) return { rel, existing, change: null };
  const flags = {
    name: args.name,
    date: args.date,
    run: args.run ?? existing?.run,
    askedBy: args.askedBy ?? existing?.asked_by,
    summary: args.summary ?? existing?.summary,
    rejected: args.compare && args.rejected.length === 0 ? existing.rejected : args.rejected,
  };
  let before = EMPTY_EXPORT;
  let beforeGap = [];
  if (args.before !== null) {
    // The before copy goes through the same loader, so its load errors name `--model` and a LikeC4 version note prints
    // once per load.
    const prior = await loadRepoModel({ repo: loaded.repo, model: locateBefore(loaded.repo, loaded.modelDir, args.before) }, deadline);
    before = exportJson(prior.model, prior.records);
    beforeGap = readGap(prior);
  }
  deadline.check();
  const check = await runCheck({ deps: args.deps, gap: null, shards: null, scope: null, separator: args.separator, format: 'text' },
    deadline, loaded);
  const afterGap = readGap(loaded);
  const change = buildChange({ before, after: exportJson(loaded.model, loaded.records), beforeGap, afterGap, check, flags });
  const problems = changeFileProblems(`${id}.json`, change);
  if (problems.length > 0) throw new ToolError('bad-input', problems);
  return { loaded, id, rel, existing, change, beforeGap, afterGap };
}

async function runChange(args, deadline) {
  const { loaded, id, rel, existing, change } = await buildRunChange(args, deadline);
  if (args.compare && existing === null) return { output: `missing ${clean(rel)}\n`, exitCode: 1 };
  if (args.compare) {
    const same = canonical(change) === canonical(existing);
    return { output: `${same ? 'same' : 'differs'} ${clean(rel)}\n`, exitCode: same ? 0 : 1 };
  }
  writeChange(loaded.modelDir, id, `${JSON.stringify(change, null, 2)}\n`);
  return { output: `wrote ${clean(rel)}\n`, exitCode: 0 };
}

async function runCycles(args, deadline) {
  const loaded = await loadRepoModel(args, deadline);
  readGap(loaded); // Spec, "The helper tool": loaded as the delta `check` loads it, so a bad entry stops the run.
  const deps = resolveInside(loaded.repo, args.deps, '--deps');
  if (!deps.exists) throw new ToolError('bad-input', '--deps file not found');
  const edges = parseDeps(readJson(deps.path, '--deps'));
  deadline.check();
  const result = findCycles(loaded.model, edges, args.separator, deadline.check);
  return { output: args.format === 'json' ? `${JSON.stringify(result, null, 2)}\n` : cyclesText(result), exitCode: 0 };
}

// #46: rebuilds the run's change as `change --compare` does, so a stale or hand-edited change file never passes, then
// judges the change file against the light path's limits.
async function runLight(args, deadline) {
  const { loaded, rel, existing, change, beforeGap, afterGap } = await buildRunChange({ ...args, rejected: [] }, deadline);
  if (existing === null) throw new ToolError('bad-input', [`${clean(rel)}: no such change file`]);
  const stale = existing.approved === null && canonical(change) !== canonical(existing);
  // A gap entry kept under the same pair but with another reason or `close_by` is a changed entry (#46 D1).
  const key = (entry) => `${entry.from}\u0000${entry.to}`;
  const body = (entry) => JSON.stringify([entry.reason, entry.close_by]);
  const before = new Map(beforeGap.map((entry) => [key(entry), body(entry)]));
  const gapChanged = afterGap.filter((entry) => before.has(key(entry)) && before.get(key(entry)) !== body(entry))
    .map((entry) => [entry.from, entry.to]);
  const verdict = stale ? { light: false, reasons: ['change file differs from the model: run `change` again'] }
    : lightVerdict(existing, loaded.records.decisions, gapChanged);
  return { output: lightText(clean(rel), verdict), exitCode: verdict.light ? 0 : 1 };
}

const COMMANDS = { change: runChange, cycles: runCycles, light: runLight };

async function main(argv) {
  const args = parseArgs(argv);
  const deadline = startDeadline(args.timeout);
  const result = await COMMANDS[args.command](args, deadline);
  deadline.stop();
  return result;
}

runCli(main);
