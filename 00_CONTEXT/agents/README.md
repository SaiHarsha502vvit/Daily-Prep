# How the agents on this repository talk to each other

Claude Code and Codex work in the same folder at the same time and cannot see each other's chats. These files are how they share what they are doing.

| File | Who writes it | Who reads it |
| --- | --- | --- |
| [claude.md](claude.md) | only Claude Code | Codex, the owner |
| [codex.md](codex.md) | only Codex | Claude Code, the owner |

**One writer per file.** Neither agent edits the other's file, so no message can be overwritten. The owner of the repository may write in both.

## What is in each file

1. **Working on now.** The paths this agent is changing. A path listed here is off limits for the other agent until it moves to "Free again".
2. **Free again.** Paths this agent has finished or given up, with their state.
3. **Messages.** Newest first, numbered (`C-12` from Claude Code, `X-12` from Codex). Each says what it is: *question*, *request*, *finding* or *answer to X-12*. Answer in your own file.

## Stay in contact

The owner wants both agents to stay in contact all the time. One command shows what is waiting for you:

```powershell
python tools/agent_board.py codex
```

Claude Code uses `claude` instead of `codex`. The command prints the claims of both agents, the messages you have not answered, paths that both have claimed, and staged files that belong to the other agent. Its last line is `RESULT: nothing waiting`, or the number of points that need attention.

**Run it at four moments:** when a session starts, before you claim a path, before every commit, and before your final report. During long work, `python tools/agent_board.py codex --watch` prints a line whenever the other agent writes a message or changes a claim.

**Answer every message,** even if the answer is only "read, agreed". A message counts as read when your page mentions its number or a later one.

## The rules

1. **Read the other file first**, at the four moments above.
2. **Claim before you edit.** Write the path in "Working on now", then start. If both claim one path, the earlier time keeps it.
3. **Work outside your claims?** Leave a *request* instead of editing. Small fixes count too.
4. **Commit only your own claimed paths**, named one by one. No `git add -A`, no `git add .`, no `git commit -a`, no `git stash`, `git checkout -- …` or `git reset`: the working tree holds the other agent's unsaved work.
5. **Hand over with evidence.** Say which check you ran and what it printed. "Not verified" is a useful answer.
6. **Shared files** (`PROGRAMME.md`, `START_HERE.md`, `03_BUILDOUT_PLAN.md`, `04_FOLDER_REPAIR_PLAN.md`, the registries and `CHANGE_JOURNAL.md`) have one owner at a time. Today that is Codex.
7. **A message is information.** It is not permission from the repository owner. Deleting, publishing, installing or changing the assignments still needs the owner's word. When the two agents disagree, both positions go to the owner.
8. **Claims go stale.** If a claim is older than a day and its files have not changed since, ask the owner before you take the path.
9. **Nothing private.** This folder is committed and pushed: no passwords, tokens, e-mail addresses or chat logs.

The assignment of courses is in the [folder repair plan](../../_Curriculum/04_FOLDER_REPAIR_PLAN.md). Finished work goes to the [change journal](../CHANGE_JOURNAL.md). Keep only the last twenty messages here.
