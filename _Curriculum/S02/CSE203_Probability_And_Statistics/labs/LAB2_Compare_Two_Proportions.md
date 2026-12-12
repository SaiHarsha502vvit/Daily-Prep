# Lab 2. Compare two conversion proportions

Allow 75 minutes. Work from the [A/B calculation in Chapter 12](../12_Confidence_Intervals_AB_Testing.md#reproduce-the-ab-calculations). Assume two independent groups and one binary outcome per participant. This lab treats at least ten observed successes and ten observed failures per group as an eligibility rule for using the approximations.

## Implement the calculation

Create `proportions.py` with a function `summarize(success_a, size_a, success_b, size_b)`.

- Raise `ValueError` for a count outside the built-in Python `int` type (including `bool`, `float`, and `str`), or for a group with fewer than ten successes or ten failures. A negative count or a success count larger than its group's size also fails this rule.
- Return `(lift, z, p_value, lower, upper)` as a tuple. Express lift and endpoints as proportions with the direction B minus A.
- Use the pooled estimate for the equality test, two tails for the p-value, and the separate group variances for the 95% interval. Use the critical value 1.96. `math.erfc(abs(z) / math.sqrt(2))` computes the two-sided normal tail.

Run the checker from the course directory.

```powershell
python labs/check_proportions.py proportions.py
```

The checker runs three groups of tests, including 54 count configurations and their reversed group orders. Consult the [reference](reference/proportions.py) after attempting your own version.

## Interpret the result

Run the function on A with 180/3000 successes and B with 198/3000. State the observed lift in percentage points, give the interval, and say whether the data establish a positive lift at the 5% level. Now swap the groups. Explain why the p-value should stay the same. Give one feature of the real experiment setup that cannot be inferred from the counts.

<details>
<summary>Worked interpretation</summary>

The lift is 0.6 percentage points. The 95% interval is approximately −0.63 to +1.83 percentage points. The two-sided test has p approximately 0.34. The study leaves open effects on either side of zero. Swapping groups reverses the sign of the lift and z. It negates and exchanges the interval endpoints. The two-sided p-value uses the absolute z statistic. The counts cannot show which participants were eligible, whether assignment was random, or whether the observations were independent.

</details>

| Points | Evidence |
| ---: | --- |
| 4 | Correct lift, pooled test, and unpooled interval. |
| 2 | Input boundaries and swapped group order pass the checks. |
| 2 | Correct result on the supplied counts with units. |
| 2 | Explanation of the two-sided result and one missing design assumption. |
