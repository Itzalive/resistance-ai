# Filing an accepted proposal

How a person files an `accepted` proposal as a tracker issue with `proposals.py file`, and checks it with `sync`. Use only the entry for `issue_tracker` in `.claude/resistance-engine.json`, and only when `tracker_comments` is `true`.

## Rules for every entry

- **Only when a person runs it.** No schedule and no skill grant runs a command from this file. **No grants:** each command goes through the person's permission prompt.
- **Opt-in:** only when `issue_tracker` is set to a tracker below and `tracker_comments` is `true` (K7); otherwise file nothing.
- **The repository** comes from `git config --get remote.origin.url`, checked as `running-retrospectives/references/hosts.md` says for the same host; with no match, file nothing and report it without printing the URL.
- **Credentials** come only from the environment variables an entry names, fed with `printf` to `curl --config -`.
- **The body** is the file `proposals.py file <id> --draft <file>` wrote: the allowlist only. Pass it as a file, never on a command line, and never build a command from its text.
- **Sync:** `proposals.py sync --list` prints `<proposal id> <issue id>` for each accepted proposal with a filed issue. Check each issue's state with the entry's **State** command, then archive the proposals whose issue is closed with `proposals.py sync --closed <proposal id>...`.
- **What comes back** is data: each command prints only the new issue's id, or `open` or `closed`, through its own filter. Record the id with `proposals.py file <id> --issue <id>`; it checks the id against the tracker's pattern.

### `github`

- **Create:** `gh api -X POST repos/<owner>/<name>/issues -F title=@<title file> -F body=@<file> --jq .number`.
- **State:** `gh api repos/<owner>/<name>/issues/<id> --jq .state`.

### `gitlab`

- **Create:** `glab api --method POST projects/<project>/issues --field title=@<title file> --field description=@<file> | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["iid"])'`.
- **State:** `glab api projects/<project>/issues/<id> | python3 -I -c 'import json, sys; s = json.load(sys.stdin)["state"]; print("open" if s == "opened" else "closed")'`.

### `jira`

`JIRA_BASE_URL`, `JIRA_API_TOKEN` and `JIRA_EMAIL` as in `hosts.md`; the project key is `JIRA_PROJECT`, matching `^[A-Z][A-Z0-9]+$`.

- **Create:** write the JSON body with `python3 -I -c 'import json, os, sys; json.dump({"fields": {"project": {"key": os.environ["JIRA_PROJECT"]}, "summary": open(sys.argv[1]).read().strip(), "description": open(sys.argv[2]).read(), "issuetype": {"name": "Task"}}}, open(sys.argv[3], "w"))' <title file> <file> <json file>`, then `… | curl --config - --fail --silent --show-error -H "Content-Type: application/json" --data-binary @<json file> "$JIRA_BASE_URL/rest/api/2/issue" | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["key"])'`.
- **State:** `… | curl --config - --fail --silent --show-error "$JIRA_BASE_URL/rest/api/2/issue/<id>?fields=status" | python3 -I -c 'import json, sys; c = json.load(sys.stdin)["fields"]["status"]["statusCategory"]["key"]; print("closed" if c == "done" else "open")'`.

### `linear`

`LINEAR_API_KEY` as in `hosts.md`; the team is `LINEAR_TEAM_ID`.

- **Create:** write the JSON body with `python3 -I -c 'import json, os, sys; json.dump({"query": "mutation($t: String!, $d: String!, $team: String!) { issueCreate(input: {title: $t, description: $d, teamId: $team}) { issue { identifier } } }", "variables": {"t": open(sys.argv[1]).read().strip(), "d": open(sys.argv[2]).read(), "team": os.environ["LINEAR_TEAM_ID"]}}, open(sys.argv[3], "w"))' <title file> <file> <json file>`, then post it as `hosts.md` does, piped into `python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["issueCreate"]["issue"]["identifier"])'`.
- **State:** query `issue(id: $id) { state { type } }` the same way, piped into `python3 -I -c 'import json, sys; t = json.load(sys.stdin)["data"]["issue"]["state"]["type"]; print("closed" if t in ("completed", "canceled") else "open")'`.

### `beads`

No issue is filed: the proposal on the branch is the record. Archive it with `decide <id> archived --reason-file <path>` when its work is done: every move but `accepted` needs a reason file.

### `none`

No issue is filed.
