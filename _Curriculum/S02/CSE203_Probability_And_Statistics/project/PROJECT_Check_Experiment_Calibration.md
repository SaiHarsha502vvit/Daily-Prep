# Project. Check the calibration of a rollout experiment

Allow five to six hours. You maintain an experiment report that presents a two-proportion test and an interval. Before trusting the report on product data, compare its behaviour under known synthetic rates against exact outcome probabilities. Reuse your checked [Lab 2 summary function](../labs/LAB2_Compare_Two_Proportions.md).

## Design

Simulate two independent groups of size 80. In a group, the number of successes is binomial. Use these three pairs of true probabilities.

| A | B | Question |
|---:|---:|---|
| 0.30 | 0.30 | At the null, how often does the report reject? |
| 0.30 | 0.40 | How often does the report detect this change? |
| 0.10 | 0.10 | How does the eligibility rule affect the result? |

Track three events that can be evaluated for every trial. Divide each count by **all** trials.

- Both groups meet the lab's eligibility rule.
- The trial is eligible and the test rejects at 0.05.
- The trial is eligible and the interval contains the known true difference.

For results conditional on eligibility, divide the second and third quantities by the first. If no trial is eligible, report that the conditional estimates are undefined.

## Implement and verify

Compute exact event probabilities by enumerating count pairs. The pair's probability is the product of its two binomial masses because the groups are independent. Add the joint mass only to events that the pair satisfies. Then estimate the three probabilities from 10,000 independent repetitions using seed 203. To match the reference run, initialize a new generator with that seed for each scenario. For every repetition, draw all 80 uniforms for A first and all 80 for B next, then evaluate eligibility. Count a success when the uniform is strictly below that group's rate. For a simulation estimate `q` based on `R` repetitions, report its estimated Monte Carlo standard error `sqrt(q(1 − q)/R)`. The standard error describes uncertainty from simulation. When all simulated indicators agree, use the exact result to discuss the rare event rather than reading a zero plug-in standard error as proof of no uncertainty.

For a hand check, use groups of size 20 at equal rates 1/2. Only the pair (10, 10) is eligible. On that pair the method does not reject and the interval covers zero. Therefore exact eligibility and eligible coverage both equal `(C(20,10)/2²⁰)²`. Eligible rejection is zero.

Run the [reference](calibrate.py) after you have your own exact and simulated results. From the course directory use

```powershell
python project/calibrate.py
```

Submit your code, run command, and a report of at most two pages. Include the exact and simulated results, the Monte Carlo standard errors, and one conclusion for each scenario. Explain why reporting an unconditional eligible-coverage probability as a confidence level would mislead the reader.

| Points | Evidence |
| ---: | --- |
| 25 | Exact count-pair enumeration, independent masses, and the hand check. |
| 25 | Reproducible simulation with independent participants and the same event definitions. |
| 25 | Clear comparison of simulation and exact values, including the conditional denominators and Monte Carlo uncertainty. |
| 25 | Interpretation of Type I error, power for the stated alternative, and eligibility at a low rate. The report states what the synthetic model assumes. |
