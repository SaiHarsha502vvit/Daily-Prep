> [B2-SE syllabus](../README.md) · [L04](../lectures/L04_Git_And_Review_Evidence.md)

# Lab 4. Review a staged change in a local repository

Allow 75 minutes. Use Git in a new scratch directory outside this curriculum. The exercise creates two commits in that practice directory and has no remote. Put only the fixture file there.

1. Run `git init`, then `git config user.name "Lab Student"` and `git config user.email "lab@example.test"` to set the practice identity in this repository.
2. Create `format.txt` containing just `default=detailed`. Run `git add format.txt` and `git commit -m "Record default output format"`.
3. Add a second line `summary=available` and run `git add format.txt`. Add a third line `theme=dark` without staging it.
4. Predict and run `git diff --cached -- format.txt` and `git diff -- format.txt`. Read the exact added line from each command.
5. Run `git commit -m "Document summary output option"`, then `git show HEAD:format.txt` and `git diff -- format.txt`. The commit contains the first two lines. The worktree diff still shows the theme line.
6. Review a hypothetical patch that adds summary output but suppresses the default detail. Write a comment that includes a caller, expected result and an exact fixture. Present it as a local note.

<details><summary>Worked checks</summary>

The cached diff adds only `summary=available`. The worktree diff adds only `theme=dark`. The second commit stores the staged state and leaves the unrelated line unstaged. For the review, invoke `BatchCli 4 batch.txt` when the file contains `A,3`. The caller expects `A ACCEPTED 1` followed by `remaining=1 accepted=1 refused=0 invalid=0`.

</details>

Award two points for each of the two diff predictions, two for showing what the commit contains, and four for a review comment with reproducible evidence.
