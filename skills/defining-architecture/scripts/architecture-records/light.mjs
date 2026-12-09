// Whether a later-stage run's change is small enough for the light path (#46): steps 4 to 6 presented as one reply.
// Pure: reads and writes nothing. The run qualifies only when its change file shows it adds relationships between
// existing elements and decisions without obligations, and nothing else; every limit it breaks is a reason.

const pair = (rel) => `${rel.from} -> ${rel.to}`;

// `change` is a change file as `change` writes it; `decisions` are the model's decision records; `gapChanged` lists the
// [from, to] pairs whose gap entry is in both copies with a different reason or `close_by` (the change file keys entries by pair only).
export function lightVerdict(change, decisions, gapChanged = []) {
  const reasons = [];
  if (change.run !== 'later-stage') reasons.push(`run is ${change.run}, not later-stage`);
  if (change.approved !== null) reasons.push('already approved');
  for (const how of ['added', 'changed', 'removed']) {
    for (const id of change.elements[how]) reasons.push(`element ${id} ${how}`);
  }
  if (change.relationships === undefined) reasons.push('relationships not listed');
  else for (const how of ['changed', 'removed']) for (const rel of change.relationships[how]) reasons.push(`relationship ${pair(rel)} ${how}`);
  for (const how of ['changed', 'removed']) for (const id of change.decisions[how]) reasons.push(`decision ${id} ${how}`);
  const byId = new Map(decisions.map((record) => [record.id, record]));
  for (const id of change.decisions.added) {
    if (byId.get(id)?.obligations !== undefined) reasons.push(`decision ${id} has obligations`);
  }
  for (const kind of ['holes', 'contracts']) {
    for (const how of ['added', 'changed', 'removed']) {
      for (const id of change[kind][how]) reasons.push(`${kind.slice(0, -1)} ${id} ${how}`);
    }
  }
  for (const [from, to] of change.gap.added) reasons.push(`gap ${from} -> ${to} added`);
  for (const [from, to] of gapChanged) reasons.push(`gap ${from} -> ${to} changed`);
  for (const [from, to] of change.gap.removed) reasons.push(`gap ${from} -> ${to} removed`);
  if (change.check.exit !== 0) reasons.push(`check exit ${change.check.exit}`);
  const added = (change.relationships?.added.length ?? 0) + change.decisions.added.length;
  if (added === 0 && change.relationships !== undefined) reasons.push('nothing added');
  return { light: reasons.length === 0, reasons };
}

export function lightText(rel, verdict) {
  return `${verdict.light ? 'light' : 'full'} ${rel}\n${verdict.reasons.map((reason) => `  ${reason}\n`).join('')}`;
}
