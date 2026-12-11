> [Syllabus](../README.md) · Lessons 4–5

# Sheet 2. Diagnose a service with incomplete evidence

Allow 75 minutes. Each problem is five points. Award two for the conclusion and three for identifying the observation, assumption or counterexample that justifies it.

1. A recursive resolver caches A at time 10 with TTL 45 s. The authoritative record changes to B at time 25. Predict a query at 54 and at 55 under ordinary expiry and instantaneous refresh. A persistent HTTP connection still uses A at time 57. Explain.
2. Compare three observations on a fresh HTTPS connection to one controlled service. The caller sees an explicit refusal, a certificate-name mismatch, and a 404 in separate runs. Give the latest confirmed boundary and the next local check in each case.
3. A candidate responds with 200 and `{"release":"v9","state":"starting"}`. The job expects v9. Explain why a status-only test passes and design one further fixture that catches an implementation checking only the state.
4. With eight units in stock, R asks for three and loses its reply. S reserves two before R retries. Give R's first receipt, S's receipt, R's replayed receipt and final stock. Which signal could let the caller stop retrying?
5. Two workers separately perform “check for receipt, decrement stock, insert receipt”. Construct an interleaving that changes stock twice if each step commits independently. How does the transaction in Lab 5 change the possible histories?
6. A service retains receipts for one hour. A mobile client can retry the original request after 24 hours. Give a concrete failure trace and two possible contract changes, including a cost for each.

<details><summary>Worked solutions</summary>

1. A expires at 10 + 45 = 55. At 54 the cache can return A for one more second. At 55 the exercise assumes it refreshes and obtains B. The existing connection has endpoint A and its own lifetime.
2. Refusal gives a transport connection failure. Check listener address and port. Name mismatch means a peer reached TLS verification. Check reference name and certificate identities. A 404 means an HTTP responder handled the request. Check path, responder identity and route configuration.
3. The response status passes the HTTP boundary. The body state fails the readiness contract. For a state-only implementation, return 200 with `{"release":"v8","state":"ready"}` while expecting v9. It must fail at the representation contract.
4. R initially gets an accepted receipt with five remaining. S is accepted with three remaining. R's retry returns the historical count five. Final stock is three. The original response or a subsequent authoritative lookup of its stored outcome can settle R's status.
5. Both lookup steps see an absent R. Their independently committed stock decrements both run before the second receipt insert encounters the uniqueness constraint. Rolling back that insert cannot undo a previously committed decrement. Lab 5 serializes writers before the lookup and commits the effect with its receipt.
6. Request R commits at noon, loses its reply and its receipt expires at 13:00. The next day the client retries R, which the service treats as a new booking. Retain receipts beyond the retry window at storage cost, or enforce a shorter retry horizon and require reconciliation afterwards at additional client and support cost. Explain how an expired operation is identified under the latter contract.

</details>
