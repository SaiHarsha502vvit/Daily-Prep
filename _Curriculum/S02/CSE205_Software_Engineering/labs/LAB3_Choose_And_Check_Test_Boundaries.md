> [B2-SE syllabus](../README.md) · [L03](../lectures/L03_Test_Boundaries_And_Regression.md)

# Lab 3. Verify two test boundaries on the same change

Allow 90 minutes. Start with the passing Lab 2 implementation and keep three copies in a scratch directory. Use the [unit checks](lab2/ReportChecks.java) and [CLI checker](check_lab1.py). Change code only in the designated scratch copy.

1. Reproduce both passing runs using the exact commands from [Lab 2](LAB2_Separate_Decisions_From_Report_Output.md).
2. In the second copy, return the analyzer's mutable working list as the report's outcomes. Predict the unit and CLI results, then run both.
3. In the third copy, change the analyzer to number outcomes by their position in the output list. Predict and run the unit and CLI cases. Explain which output contains a line number.
4. Submit a table of predicted and observed results. Add one independent assertion for a behaviour that fails on a corrupt report but could be hidden by the renderer.

<details><summary>Worked explanation</summary>

The correct implementation passes both suites. The mutable-report case fails the assertion that the list can never be changed by the caller, while its CLI outputs remain correct. Numbering by outcome position fails when blank input precedes a relevant outcome. The CLI checker also detects it when an invalid line follows a blank line, because error lines show their physical number. An independent example can assert that a valid accepted outcome after a blank line retains the correct physical line, even though the acceptance text does not print it.

</details>

Award two points for each correct prediction with a reason, then up to four points for the independent assertion and the evidence that it distinguishes the wrong version.
