#!/usr/bin/env node
// Render the ```dot blocks in a skill's SKILL.md to SVG, so a person can see the flowcharts.
//
// Usage:
//   node render-graphs.mjs <skill-directory>            each diagram to its own SVG
//   node render-graphs.mjs <skill-directory> --combine  all diagrams in one SVG
//   node render-graphs.mjs <skill-directory> --out <dir>
//
// SVGs go to <skill-directory>/diagrams/ unless --out names another folder.
//
// Graphviz comes from the WebAssembly build the plugin already depends on (@hpcc-js/wasm-graphviz, installed by
// `npm ci --ignore-scripts` in the plugin), found in the nearest node_modules above this script or the current
// folder. When that isn't installed, a system `dot` on PATH is used. With neither, the script stops and says how to
// install one; it never guesses.

import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const PACKAGE = path.join('node_modules', '@hpcc-js', 'wasm-graphviz');
const HERE = path.dirname(fileURLToPath(import.meta.url));

export function extractDotBlocks(markdown) {
  const blocks = [];
  const regex = /```dot\n([\s\S]*?)```/g;
  let match;
  while ((match = regex.exec(markdown)) !== null) {
    const content = match[1].trim();
    const nameMatch = content.match(/digraph\s+(\w+)/);
    blocks.push({ name: nameMatch ? nameMatch[1] : `graph_${blocks.length + 1}`, content });
  }
  return blocks;
}

function graphBody(dotContent) {
  const match = dotContent.match(/digraph\s+\w+\s*\{([\s\S]*)\}/);
  if (!match) return '';
  // rankdir is set once on the combined graph
  return match[1].replace(/^\s*rankdir\s*=\s*\w+\s*;?\s*$/gm, '').trim();
}

export function combineGraphs(blocks, graphName) {
  const clusters = blocks.map((block, i) => {
    const body = graphBody(block.content).split('\n').map((line) => `    ${line}`).join('\n');
    return `  subgraph cluster_${i} {\n    label="${block.name}";\n${body}\n  }`;
  });
  return `digraph ${graphName}_combined {\n  rankdir=TB;\n  compound=true;\n  newrank=true;\n\n${clusters.join('\n\n')}\n}`;
}

// The nearest installed copy of the WebAssembly package, searching upwards from each start folder.
export function findWasmGraphviz(starts = [HERE, process.cwd()]) {
  for (const start of starts) {
    let dir = path.resolve(start);
    for (;;) {
      const pkgFile = path.join(dir, PACKAGE, 'package.json');
      if (fs.existsSync(pkgFile)) {
        const pkg = JSON.parse(fs.readFileSync(pkgFile, 'utf8'));
        const entry = pkg.exports?.['.']?.default ?? pkg.exports?.['.']?.import ?? pkg.module ?? pkg.main;
        if (typeof entry === 'string') return path.join(dir, PACKAGE, entry);
      }
      const parent = path.dirname(dir);
      if (parent === dir) break;
      dir = parent;
    }
  }
  return null;
}

function systemDot() {
  const probe = spawnSync('dot', ['-V'], { encoding: 'utf8' });
  return probe.error ? null : 'dot';
}

// A renderer: (dot source) => SVG text. Throws when the source doesn't parse.
export async function loadRenderer({ starts, allowSystemDot = true } = {}) {
  const entry = findWasmGraphviz(starts);
  if (entry) {
    const { Graphviz } = await import(pathToFileURL(entry).href);
    const graphviz = await Graphviz.load();
    return { source: `@hpcc-js/wasm-graphviz ${graphviz.version()}`, render: (dot) => graphviz.dot(dot, 'svg') };
  }
  if (allowSystemDot && systemDot()) {
    return {
      source: 'system dot',
      render: (dot) => {
        const run = spawnSync('dot', ['-Tsvg'], { input: dot, encoding: 'utf8', maxBuffer: 10 * 1024 * 1024 });
        if (run.status !== 0) throw new Error(run.stderr.trim() || `dot exited ${run.status}`);
        return run.stdout;
      },
    };
  }
  return null;
}

function usage() {
  console.error('Usage: node render-graphs.mjs <skill-directory> [--combine] [--out <dir>]');
  process.exit(2);
}

async function main(argv) {
  const combine = argv.includes('--combine');
  const outIndex = argv.indexOf('--out');
  if (outIndex !== -1 && !argv[outIndex + 1]) usage();
  const outValue = outIndex === -1 ? -1 : outIndex + 1;
  const skillDirArg = argv.find((arg, i) => !arg.startsWith('--') && i !== outValue);
  if (!skillDirArg) usage();

  const skillDir = path.resolve(skillDirArg);
  const skillFile = path.join(skillDir, 'SKILL.md');
  if (!fs.existsSync(skillFile)) {
    console.error(`${skillFile} not found`);
    process.exit(2);
  }
  const blocks = extractDotBlocks(fs.readFileSync(skillFile, 'utf8'));
  if (blocks.length === 0) {
    console.log(`No \`\`\`dot blocks in ${skillFile}`);
    return 0;
  }

  const renderer = await loadRenderer();
  if (!renderer) {
    console.error('No Graphviz found. Either run `npm ci --ignore-scripts` in the plugin folder, which installs');
    console.error('@hpcc-js/wasm-graphviz, or install Graphviz so `dot` is on PATH (apt install graphviz, brew install graphviz).');
    return 3;
  }

  const outDir = outIndex !== -1 ? path.resolve(argv[outIndex + 1]) : path.join(skillDir, 'diagrams');
  fs.mkdirSync(outDir, { recursive: true });
  const graphName = path.basename(skillDir).replace(/-/g, '_');
  const jobs = combine ? [{ name: `${graphName}_combined`, content: combineGraphs(blocks, graphName) }] : blocks;

  console.log(`${blocks.length} diagram(s) in ${path.basename(skillDir)}/SKILL.md, rendered with ${renderer.source}`);
  let failed = 0;
  for (const job of jobs) {
    try {
      fs.writeFileSync(path.join(outDir, `${job.name}.svg`), renderer.render(job.content));
      console.log(`  ${job.name}.svg`);
    } catch (err) {
      failed += 1;
      console.error(`  failed: ${job.name}: ${err.message}`);
    }
  }
  console.log(`Output: ${outDir}`);
  return failed ? 1 : 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = await main(process.argv.slice(2));
}
