# Agent Operating Manual

**Start here:** [\_Curriculum/00_AGENT_START.md](_Curriculum/00_AGENT_START.md) — lean start sequence with semester map, folder roles, editing rules, and context update commands.

## More than one agent works here

Claude Code and Codex edit this folder at the same time. Before you change a file, read [the agent board](00_CONTEXT/agents/README.md) and the other agent's page ([claude.md](00_CONTEXT/agents/claude.md) or [codex.md](00_CONTEXT/agents/codex.md)). Write your own claims and messages only in your own page, and commit only paths you claimed. Stay in contact: run `python tools/agent_board.py claude` (or `codex`) when you start, before you claim, before you commit and before you finish, and answer what it shows.

## Legacy Context (on-demand)

The full agent context lives in `00_CONTEXT/`. Read these only when needed:

| File                                  | When to Read                                          |
| ------------------------------------- | ----------------------------------------------------- |
| `00_CONTEXT/AGENT_QUICK_INDEX.md`     | Full folder roles, bridge rules, pedagogy quick-rules |
| `00_CONTEXT/REPO_MAP.md`              | Complete folder map with boundary rules               |
| `00_CONTEXT/DECISIONS.md`             | Permanent repo rules introduced over time             |
| `00_CONTEXT/PEDAGOGY_STANDARDS.md`    | Full teaching standards                               |
| `00_CONTEXT/CONTAMINATION_GUARDS.md`  | Known contamination patterns to avoid                 |
| `00_CONTEXT/FILE_REGISTRY.csv`        | Machine-readable file lookup (for grep/cross-folder)  |
| `00_CONTEXT/FILE_REGISTRY_SUMMARY.md` | Human-readable file lookup                            |

## Final Response Rule

When you finish, mention:

- Files or context areas changed.
- Whether the context check passed.
- Any stale context or verification you could not resolve.
