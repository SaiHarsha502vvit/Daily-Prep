> [B2-SE syllabus](../README.md) · [Lab 4](../labs/LAB4_Review_A_Staged_Change.md)

# L04. Review the change that will actually be committed

| | |
| --- | --- |
| **Why this matters** | A reviewer needs to know which changes belong to a feature and which evidence supports them. |
| **What you can do afterwards** | Distinguish committed, staged and working content. Read a focused diff and give a review comment grounded in user-visible behaviour. |
| **Time and route** | 75 minutes for the trace, then Lab 4. |
| **Verified on** | JDK 21.0.7, Python 3.13.14 and Git on Windows 11 as used by the linked exercise. |

## Before you start

[L01](L01_Requirements_And_Compatibility.md) defines the intended CLI change. [L03](L03_Test_Boundaries_And_Regression.md) establishes the tests that belong in a review.

## The big picture

Git keeps a committed snapshot, a staging area for the next snapshot, and files you can edit. These can contain three different versions of the same file. Choose a comparison by asking which two versions you want to compare. A useful code review then connects the actual diff to a requirement and a check. Review uncommitted edits separately from the changes the next commit will contain.

```mermaid
flowchart LR
    A["Committed snapshot"] --> B
    B["Staged snapshot"] --> C
    C["Working files"] --> D
    D["Review evidence"]
```

**How to read this diagram.** Compare the first two for the change staged for commit. Compare the middle and working copies for remaining edits. Use the intended feature and its tests to decide what belongs.

## 1. Compare three snapshots

In an isolated practice repository, the committed file `format.txt` says `default=detailed`. Add `summary=available`, stage the file, then add an unrelated line `theme=dark` without staging it.

| View of the file | Contains summary line? | Contains theme line? |
| --- | --- | --- |
| Committed version | No | No |
| Staged version | Yes | No |
| Working file | Yes | Yes |

`git diff --cached -- format.txt` compares staged content with the committed version, so it shows the summary line. `git diff -- format.txt` compares the working file with the staged file, so it shows the theme line. A plain `git commit` records the staged file. It does not include the unstaged theme line.

<details><summary>Predict the result of another git add</summary>

Staging the file again puts both lines into the staged copy. The cached diff now shows both additions and the worktree diff is empty for that file.

</details>

## 2. Write a review comment that the author can act on

Suppose the code suppresses per-line output regardless of the new option. The program still prints a correct summary, so the new-mode test passes. The prior default invocation has changed. Refer to the changed output branch and supply a reproducible fixture.

| Evidence | What to say in review |
| --- | --- |
| Default CLI loses the decision lines | The unconditional output guard changes the existing report format. Try the same sample using the old invocation. It should still print an acceptance line and a summary. |
| New CLI suites pass | Keep those tests. Add or rerun a compatibility fixture that invokes the program without the new flag. |
| A formatting-only note | Treat it as a separate comment from the behaviour break, so the author can prioritise the defect. |

<details><summary>Predict whether a patch containing extra changes makes the feature fail</summary>

The unrelated line may have no runtime effect. It still makes the review harder to reason about because the reviewer must decide whether the extra change is part of the requirement. Keep a focused patch and put unrelated work in a separate change.

</details>

See [the Git diff reference](https://git-scm.com/docs/git-diff) for the exact comparisons.

## Common misconceptions

An empty worktree diff does not prove there is nothing to commit. Read the staged diff as well. A passing test without an invocation and fixture can be hard for the reviewer to reproduce.

## Key terms

- Staging area is the snapshot Git prepares for the next commit.
- Working tree is the files you can edit.
- Compatibility finding identifies a supported caller whose behaviour changes unexpectedly.

## The lesson on one page

Know which snapshots the diff compares. Keep the patch tied to one requirement. In review, identify the changed behaviour, provide a small fixture and say what the caller should observe.

## Self-test

Predict each answer before opening the solution.

1. Which command shows staged changes against the committed version?
2. Which command shows unstaged changes to a tracked file?
3. Where does a plain commit take its file content from?
4. What happens to an unstaged edit to a staged file during that commit?
5. Which is stronger review evidence, 'it breaks' or an exact old invocation with an expected output?
6. What should be rerun after fixing a broken default report?

<details><summary>Worked answers</summary>

1. git diff --cached.
2. git diff, optionally with the file path.
3. The staging area.
4. It stays in the working file after the commit.
5. The invocation and expected output can be reproduced.
6. Both the original compatibility checks and the new feature checks.

</details>

**Next:** verify your prediction in [Lab 4](../labs/LAB4_Review_A_Staged_Change.md).
