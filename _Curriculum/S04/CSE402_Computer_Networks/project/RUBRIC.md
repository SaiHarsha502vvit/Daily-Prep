# Release qualification rubric

| Dimension | Points | Evidence for full credit |
| --- | ---: | --- |
| Protocol observations | 25 | Correctly distinguishes refusal, identity verification and HTTP outcomes, including absence of a status before HTTP. |
| Representation contract | 25 | Correctly handles complete, truncated, stale, malformed and wrong-media responses. Uses the requested release as input. |
| Implementation and independent test | 25 | Uses the supplied TLS context, closes resources, bounds the wait, runs all 13 cases and demonstrates one additional distinguishing fixture. |
| Operational reasoning | 25 | Shows a reproducible command, promotion decision, next observation for each failed candidate, and the distinction between a readiness retry and a booking retry. |

For each row award 15 points for the main behaviour, 5 for a distinguishing failure case, and 5 for a clear explanation tied to the submitted evidence. The executable checks cover the specified fixture. Grade the additional test and report by inspection.
