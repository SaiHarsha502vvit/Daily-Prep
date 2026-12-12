# Lab 1. Bound the busiest server's load

Use the [load-balancer challenge in Chapter 10](../10_Inequalities_LLN_Convergence.md#section-challenge) and [the binomial model in Chapter 6](../06_Common_Discrete_Distributions.md). Allow 60 minutes. You need Python 3. Run the commands from the CSE203 course directory.

A dispatcher routes each of `requests` requests independently and uniformly among `servers` servers. An alert fires when any server receives **at least** `threshold` requests. Find the exact probability for a specified server and a bound for the whole fleet.

## Implement the model

Create `load.py` with these functions. Inputs satisfy `requests >= 0`, `servers >= 1`, and `threshold >= 0`. Both functions return a `Fraction`.

1. `server_tail(requests, servers, threshold)` returns the probability that one specified server reaches the threshold.
2. `fleet_upper_bound(requests, servers, threshold)` returns the smaller of 1 and the sum of the individual server probabilities.

For exactly `hits` requests to the specified server, choose their positions with `math.comb(requests, hits)`. Each remaining request has `servers - 1` possible destinations. This counts ordered assignments because each request has a position. Every assignment has probability `1 / servers ** requests`. Sum the counts for `hits` at or above the threshold and divide once. If the range below the threshold has fewer terms, subtract that sum from the total number of assignments. This keeps the 10,000-request check practical.

Predict the results for two requests and two servers at thresholds 1 and 2. Enumerate the four assignments by hand. At threshold 1, the specified server reaches the threshold in three assignments. Multiplying 3/4 by the two servers gives 3/2, so the fleet bound is 1. At threshold 2, the specified server reaches the threshold in one assignment. The fleet bound is 1/2 and equals the actual fraction because both servers cannot receive two requests in the same run.

## Check and explain your result

```powershell
python labs/check_load.py load.py
```

The checker compares the tail with exhaustive assignments, exact counts for larger systems, and both Chapter 10 bounds from exact single-server tails. It checks the inclusive threshold and the cap at 1. The checker allows 15 seconds for the full run. If it times out, use the shorter sum described above for large cases. A successful run prints `Assessment checks passed.` Use the [reference](reference/load.py) after completing your implementation.

Write a short explanation for the 10,000-request, 100-server data from Chapter 10. Compute the union bounds from the exact single-server tails at thresholds 130 and 150. Compare them with the Chernoff-based bounds in the chapter. Explain why the fleet calculation gives an upper bound even though the server counts share a fixed total.

### Marking guide

| Points | Evidence |
| ---: | --- |
| 4 | The single-server function counts assignments and includes exactly the threshold. |
| 2 | The fleet function multiplies, caps at 1, and handles zero requests and one server. |
| 2 | The two larger-system results are reported and compared to the chapter bounds. |
| 2 | The explanation connects fixed-total dependence to the use of the union bound. |

<details>
<summary>Numerical check for the report</summary>

The bounds from the exact single-server tails are approximately **0.2175** for threshold 130 and **0.0001657** for threshold 150. Chapter 10 gives the looser bounds **1** and **0.02404**. Each destination changes one server count and the counts sum to 10,000. The union bound follows by counting any outcome in the union at least once in the sum, including outcomes that appear in multiple server events.

</details>
