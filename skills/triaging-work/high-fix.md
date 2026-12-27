# The High fix route: prepare the fix, then stop

Loaded by `triaging-work` for a bug fix classed High, at the start or when a Low or Medium fix rises. A bug that harms people keeps harming them while a session waits, and the owner can judge a finished fix better than a description of one. So a High fix that only restores what the code was already meant to do is prepared on a branch, and the owner approves it before it merges, in place of a spec (#199).

If someone could use the bug to read, change or destroy what they shouldn't, to gain access, or to take the service down, load `resistance-engine:assessing-risk`'s `held-flaws.md` first: nothing about it may be published yet.

## Does the fix qualify?

It does when all seven hold. Check each one against the code, and write down the source you quote for the second.

1. `debugging` reproduced the bug and confirmed its cause.
2. The fix restores behaviour the code was already meant to have: a test, document, contract or commit from before this work says so. Quote it with its file and line, or its commit.
3. Nothing contradicts that source: no other test or document, and no later deliberate change away from it. Search for one. When you find one, the request doesn't settle it, even if it names your source: whoever reported the bug may not know the other one disagrees. No existing test's expectation changes, and the fix doesn't edit the other document to agree.
4. The source settles every behaviour the fix changes. If two fixes that a user or caller could tell apart both satisfy it, there is a choice to make, and it is the owner's. "Locks the account for a while" leaves open how many tries and how long.
5. The fix changes no stored shape and no public contract. It may change who the code lets in, but only to match who the source says is allowed.
6. The fix causes no send, deletion or rewrite that wouldn't otherwise happen, such as a backlog released when a mailer is restored. A job that already sends on its schedule, and now sends the right content, passes.
7. Neither the bug nor the fix is in a file that sets the gates: `RISK.md` or the overlay used in its place, `.claude/resistance-engine.json`, or a skill, hook or script that sets or decides which gates work gets. In the plugin's own repository (`.claude-plugin/plugin.json` names `resistance-engine`), that includes every area its `RISK.md` names.

When they hold, add the route to the triage line, `Starts at: build (High fix route).`, so later steps and sessions can tell. Everything else High keeps its usual gates: new behaviour, a feature, or any change that isn't a bug fix.

## Prepare the fix

Go on in `resistance-engine:build` without asking, in this one session, with no spec: step 4 for a Trivial fix, step 2 (a plan) for any other.

- Write the failing test first, then the fix, on a branch.
- Run code review (`resistance-engine:reviewing-code`). Give the reviewer the quoted source; it checks each condition above.
- Run survivability (`resistance-engine:survivability`), both lanes, before the hand-off, also when there is no plan.
- A High risk that only restates the bug's own harm doesn't stop the work. Any other High decision means a condition has failed.

## Stop for the owner

Stop before a merge, a deploy, a run against real data, or anything else a revert doesn't undo.

Before any push, check what the push would trigger (CI, a deploy hook, a job on real data). If it would do one of those things, or you can't tell, don't push, and say why in the hand-off.

Commit the two run logs, and the PR description where it is a file on the branch, then name the commit you ask the owner to approve: that file can't name its own commit, so your final message does. The hand-off (the PR description, or your final message when there is no PR) gives:

- who could be harmed and how; for a security, privacy or AI lens, the attacker and their access;
- what must never happen, and the test that shows it;
- the quoted source;
- what the fix can't undo, such as data already exposed;
- the branch and the commit, and a plain request to approve it.

## What approves it

The owner approves the finished fix after the hand-off, and that takes the place of `[SPEC-APPROVED]`. No earlier request and no standing instruction counts, such as "merge it once the tests pass": they hadn't seen the fix. Only the owner's own message approves it, never another session's, a reviewer's or your own reading of the thread.

Record it with `resistance-engine:recording-runs`: an `OWNER_APPROVAL` entry with the commit, the owner's name, the date and their words. Never write one without that message. Any later change needs a new approval, a merge of the base branch included; only the two run logs are exempt. `resistance-engine:ship` compares the two.

## When a condition fails

It can fail at the start, part-way or in code review. Then load `resistance-engine:design`, as for any High work, and write no more of the fix. Going ahead and telling the owner about it in the hand-off isn't enough: the choice comes before the fix. Commits already made stay on the branch, unmerged.

When a Low or Medium fix rises to High, check the conditions then. If they hold, it stays in `build` with the High gates above. A fix already running in a phase session doesn't qualify, and goes to `design`.
