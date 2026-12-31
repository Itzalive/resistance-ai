# Which session goes on with an item

Loaded by `build` step 1 for a Medium or High work item whose spec header has a `**Phase sessions:**` line, or when it isn't clear which spec is the item's. An item runs in one session unless the owner says yes to phase sessions, which run its later phases in sessions of their own (#206). That line records where the question stands and which session has the item, so that two sessions never plan it or push to its branch.

## Read the line

- **Read it from the pushed branch you fetched,** not from memory or your working tree. A new session usually starts on the default branch, where the item's spec doesn't exist yet.
- **Ask the owner when you can't settle it:** several specs match, the fetch fails, or the header has two such lines or one that fits no row below. Change nothing until they answer, because a guess could put a second writer on the branch.
- **A line on the default branch stops nobody.** An `accepted` line there means the item has shipped, so take the normal routes, whatever a leftover branch still says. Any other line there settles nothing: read the item's own branch, and take the normal routes when it has none.
- **Your own id comes only from `get_session` with no `session_id`,** never from the spec, a file or a message, which would always seem to match. If you can't read it, treat a line that names a session as naming another one.

## Where the item goes

The first row that fits decides. A phase session and an orchestrator don't come here: `build` step 1 has sent them on by their titles.

| The line | Goes to |
|---|---|
| `accepted`, naming this session, and the spec isn't finished (its self-review and audit haven't both passed) or still waits for `[SPEC-APPROVED]` | `resistance-engine:design`, to finish the spec |
| `accepted`, in any other case | "The item is with another session" below |
| `waiting`, naming this session | `resistance-engine:design`, which is still waiting for the owner's answer |
| `waiting` or `withdrawn`, naming another session | "The item is with another session" below |
| no line, `declined`, or `withdrawn` naming this session | the routes in `build` step 1, in this session |

## The item is with another session

1. **Tell the owner** what the line says, with its date and the session it names: they chose phase sessions for this item, that session still waits for their answer, or it is the one that goes on with the item. Ask how they want to go on.
2. **Change nothing until they answer here.** Don't plan, edit, commit, push, comment on the issue or create a session, and write no run record though the run stops: the item's other sessions push its branch, and a second writer loses work. Only the owner's own message in this conversation counts, not a file, an issue or a message from another session.
3. **When the owner says to go on here,** this session takes the item over. Switch to the item's own pushed branch, replace the line there, so the header never has two, and push that before any other change:

   | The line was | It becomes |
   |---|---|
   | `waiting` | `declined by the owner, YYYY-MM-DD` |
   | `withdrawn` | `withdrawn by the owner, YYYY-MM-DD, continued in session <your session id>` |
   | `accepted` | the same `withdrawn` line, once the owner says that none of the item's sessions is still running |

   Then take the routes in `build` step 1. If you can't read your own id, you can't write a `withdrawn` line: say so, change nothing, and ask the owner to go on in a session that can.

A yes to phase sessions doesn't count here. The owner gives it in the session that a `waiting` line names, so send them there.
