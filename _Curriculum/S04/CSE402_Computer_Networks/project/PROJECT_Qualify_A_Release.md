> [Syllabus](../README.md) · [Lab 4 fixture](../labs/LAB4_Locate_The_Failing_Layer.md) · [Rubric](RUBRIC.md)

# Project. Would you promote this release?

A deployment job requests the booking service's readiness resource over HTTPS. Yesterday it approved version v7 because it got HTTP 200. The responder was still running v6. Write the client that an SDE would ship, the checks an SDET would trust and the evidence an operator would use to decide whether to promote.

## Inputs and contract

Implement `inspect_release(host, port, path, expected_release, context)` in a copy of [the starter](release_probe.py). Make one HTTPS GET to the supplied local endpoint, use its supplied certificate-verifying context and a finite timeout, and close the connection in all cases. Return a pair `(category, status)`. This exercise covers the cases in the table. Keep an unexpected error diagnosable. A new timeout or remote disconnect before the status line, for example, supplies different evidence from an explicit refusal.

| Observation | Category | Status |
| --- | --- | --- |
| TCP explicitly refuses the connection | `refused` | `None` |
| The presented certificate fails verification | `identity` | `None` |
| A valid status line reports anything other than 200 | `http` | Actual code |
| Status 200, but connection ends before the declared length | `incomplete` | 200 |
| Fully received 200 representation fails the contract | `contract` | 200 |
| Fully received 200 representation meets the contract | `ready` | 200 |

A valid representation is UTF-8 JSON, has media type `application/json` (optional parameters allowed), and is an object with `state` equal to `ready` and `release` equal to the caller's expected string. Additional fields are allowed. A non-200 status settles that case immediately. For a 200, read the complete body before interpreting it.

## Milestones

1. **Specify.** Draw a decision table before coding. For each row, write the last thing that succeeded and the earliest observation needed to distinguish that row.
2. **Implement and test.** Work from `project/` with the [Lab 4 environment](../labs/LAB4_Locate_The_Failing_Layer.md). Run `python check_project.py PATH_TO_YOUR_COPY`. Expect `13/13 cases passed`. Add an independent case for a fully received JSON object missing the release field. Explain how it differs from a truncated body. Python's JSON decoder accepts extensions such as `NaN` by default. Configure it to reject those extensions for this contract.
3. **Release decision.** Write a one-page report comparing `/current`, `/stale`, `/partial` and the mismatched identity. Include expected release, category, status, next diagnostic step, and whether to promote. A complete report also explains why a readiness GET can be retried in this fixture and why retrying a booking requires the contract from [Lab 5](../labs/LAB5_Recover_A_Lost_Reply.md).
4. **Handoff.** Submit the implementation, independent test, commands, output and decision report. A peer should be able to run them against the supplied fixture without changing system trust settings.

<details><summary>Reference and review</summary>

The [reference implementation](reference/release_probe.py) checks status before decoding successful responses. A truncated representation raises an incomplete-read exception before JSON interpretation. The wrong release is a complete representation that fails the business contract. Test the reference using `python check_project.py reference/release_probe.py`.

</details>
