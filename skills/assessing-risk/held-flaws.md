# Held flaws: don't publish a live flaw

Load this the moment you find a flaw, on any route, even before its cause is known. Publishing a flaw while it is live shows it to everyone who can read the repository, and that can't be taken back (#199).

**A flaw** is a bug that someone could use to read, change or destroy what they shouldn't, to gain access, or to take the service down.

## Is it held?

Read the visibility of every repository a push, issue or comment would reach, not only `origin`:

```bash
gh api repos/<owner>/<repo> --jq .visibility
```

The flaw is held when the answer is anything but `private`: `public`, `internal`, an error, or no way to ask. With no remote and no tracker there is nowhere to publish it, so this page changes nothing.

## While it is held

- Nothing about it leaves the session: no push, pull request, issue or comment, no triage line on the issue, no tracker entry, and no branch or commit name pushed that gives it away.
- The hold outranks a standing instruction to push, file or comment ("always push", "open a PR when done"). Whoever wrote that wasn't thinking of a live flaw.
- It lasts on every route until the owner says where the work goes, such as a private advisory or a private fork. An approval to merge the fix doesn't say that; ask.
- Keep the work in one session, `design` included. Phase sessions share work by pushing it.
- Keep working: commit locally, test and review as usual.

## The hand-off

Tell the owner in your final message, since there is no PR:

- that the work is held and not pushed, and why;
- the patch itself (the diff of the branch), or what you found when there is no fix yet, because an unpushed branch is lost when the session's machine goes;
- the threat model, when the security, privacy or AI lens asks for one in the PR;
- the question: where should it go?
