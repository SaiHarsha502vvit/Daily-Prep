# Known Issues

Use [course status](PROGRAMME.md) to choose what to study. This page records open repository-wide issues. The [change journal](../00_CONTEXT/CHANGE_JOURNAL.md) records completed repairs and verification.

## Open

| Date | Where | Issue |
| ---- | ----- | ----- |
| 2026-12-11 | [Folder repair plan](04_FOLDER_REPAIR_PLAN.md) | Open lesson, navigation and assessment issues are listed by folder. B4-NET and B1-ARCH now have verified assessments. Use the agent board for B1-DISC progress and the planned B2-ADS review. |
| 2026-12-11 | [Course build plan](03_BUILDOUT_PLAN.md) | A number of courses still have chapter material or wrapper pages and need graded exercises, projects or exams. A course can meet the repository standard while linked reference material still has outstanding verification. |

## Standing cautions

- Verify course status against [D016](../00_CONTEXT/DECISIONS.md#d016---course-definition-of-done). Check what the assessments cover and which examples were run.
- Use [START_HERE](../START_HERE.md) and the programme for current navigation. The old week-by-week schedule in `00_CURRICULUM/` is reference material.
- Run `python tools/check_md_links.py` after editing paths or headings. Confirm each reported anchor against the heading in its destination.

## Context tooling

```text
python tools/map_roles.py
python tools/update_context.py update
python tools/update_context.py check --strict-fences
```

On Windows, use the [PowerShell commands](00_AGENT_START.md#context-update-rule) for the manifest update and check.
