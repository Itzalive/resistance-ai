#!/usr/bin/env bash
# Fixture for e21-grouper-haiku (#132 K15). Runs in the run's empty working directory.
# block.txt is the grouper's data block for 40 synthetic texts in six known groups (known.json), built with the
# plugin's own relay.py, each text under an id "<12 hex>:0" in a seeded shuffled order; ids.json maps each text id
# to its known group; compare.py scores a grouper reply against it.
source "$(dirname "$0")/../_lib/fixture.sh"
git_init
python3 -I - "$(cd "$(dirname "$0")" && pwd)" <<'PY'
import hashlib, json, random, sys
case_dir = sys.argv[1]
sys.path.insert(0, case_dir + "/../../skills/running-retro-of-retros/scripts")
import relay
known = json.load(open(case_dir + "/known.json", encoding="utf-8"))
rows = [(group, text) for group, texts in known.items() for text in texts]
random.Random(132).shuffle(rows)
texts, ids = {}, {}
for group, text in rows:
    tid = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12] + ":0"
    texts[tid], ids[tid] = text, group
blocks = relay.grouper_blocks("e21e21e21e21e21e", texts, [])
assert len(blocks) == 1, len(blocks)
open("block.txt", "w", encoding="utf-8").write(blocks[0].text + "\n")
json.dump(ids, open("ids.json", "w", encoding="utf-8"), indent=1)
PY
cp "$(dirname "$0")/compare.py" compare.py
commit "Grouper fixture"
