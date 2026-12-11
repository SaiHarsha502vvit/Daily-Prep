> [B4-NET syllabus](../README.md) · [Previous lesson](L03_Connections_Streams_And_Acknowledgements.md) · [Lab 4](../labs/LAB4_Locate_The_Failing_Layer.md)

# L04. A name resolves. How far did the request get?

| | |
| --- | --- |
| **Why this matters** | A failing acceptance test can report the same user-visible symptom for a wrong address, an unavailable listener, or a missing HTTP route. Each leaves different evidence. |
| **Learning outcomes** | Trace an HTTPS request, derive the lifetime of a cached DNS answer, explain certificate identity checks and diagnose a failed request from observations. |
| **Time and route** | Core trace 30 minutes · DNS and TLS details 25 minutes · Lab 75 minutes. |
| **Tested with** | The [lab fixture](../labs/lab4/observe_service.py) uses a loopback HTTP service with TLS. The public DNS delegation and cache timing below are a paper exercise. |

## Before you start

Keep three pieces of the URL separate. In `https://catalog.example/items/7`, the scheme asks for HTTPS, the hostname identifies the service, and the path names the resource. In this lesson the client starts a fresh HTTP/1.1 connection over TCP. Connection reuse and HTTP/3 change parts of that sequence.

## The big picture

```mermaid
sequenceDiagram
  participant C as Client
  participant R as Resolver
  participant S as Service
  C->>R: Resolve the hostname
  R-->>C: Candidate address
  C->>S: Connect to address and port
  C->>S: Negotiate TLS and verify service identity
  C->>S: Send HTTP request
  S-->>C: Return status and representation
```

**How to read this diagram.** Move down one boundary at a time. An address gives the client somewhere to try. A successful TCP connection establishes transport to the peer. Certificate verification authenticates the requested identity under the client's trust configuration. The HTTP exchange is where the client finds out what happened to its request.

## Where the address comes from

A stub resolver typically asks a recursive resolver for the host's address. When the recursive resolver lacks usable cached data, it can follow referrals from root to top-level domain to authoritative servers. An authoritative answer supplies an address or another name to resolve. Cached referrals or answers can shorten the trip. A local hosts entry can supply an address without a DNS packet. Lab 4 uses the operating system’s lookup for `localhost`.

| Time since start | Event in an ideal TTL cache | Result |
| --- | --- | --- |
| 0 s | Receive address A with TTL 60 s. | Cache A until time 60. |
| 20 s | Authority replaces A with B. | This cache still holds A with 40 s remaining. |
| 59 s | A client asks again. | Return A with 1 s remaining. |
| 60 s | A new query arrives after expiry. | Refresh from a source of current data. If it returns B, cache B with the new TTL. |

Predict what happens when a lookup returns B but a caller is still using an existing connection to A.

<details><summary>Answer</summary>

An existing TCP connection is bound to its endpoint addresses and ports. Updating a DNS answer does not move its bytes to B. A caller opening a new connection can select B. The table models ordinary positive caching and excludes serve-stale policies.

</details>

## Separate identity from routing

The lab connects to `127.0.0.1` and presents a certificate issued for `localhost`. The test client trusts that certificate for the exercise. When it asks to authenticate `other.test`, the TCP connection can succeed but certificate identity verification fails. The lab changes only the reference name. When it supplies `localhost`, validation can succeed. A certificate also has to pass the relevant trust and validity checks. [RFC 9525 describes service identity verification](https://www.rfc-editor.org/rfc/rfc9525.html#section-6).

| Observation at the client | Inference supported by this probe | Next check |
| --- | --- | --- |
| Host lookup returns an address | The resolver supplied a candidate. | Verify the configured address and port. |
| The local connection is refused | The connection did not reach an accepting listener in this fixture. | Check the bound address, port and listener state. |
| TLS identity validation fails | The peer responded to the TLS exchange. | Compare the requested name with the certificate identities and trust settings. |
| The client receives HTTP 404 | An HTTP responder handled this request. | Check the path, route and responding service. |
| The client receives 200 with the wrong body | An HTTP request succeeded at the status boundary. | Compare the response body with the application's contract. |

A proxy can generate an HTTP response itself. In a deployed system, correlate client and server logs before attributing a response to a particular backend process.

## Practice

1. A fixture returns `404 missing` for `/missing`. Which stages succeeded and what does the result establish about `/ready`?
2. Your test asserts only status 200 for `/ready`. A release returns `200 starting` instead of `200 ready`. Which assertion would expose the change?

<details><summary>Worked answers</summary>

1. For this fresh HTTPS probe, the caller connected, verified the service identity and exchanged HTTP messages. It learned the outcome for the requested path. Probe `/ready` separately.
2. Check the response body against the readiness contract as well as status. Record both status and body so another engineer can reproduce the observation.

</details>

## Common misconceptions

A resolved address gives no evidence by itself about whether the application is listening. A TLS error happens before an HTTP status can be returned on that attempted handshake. A successful status can still carry a value that violates the application's contract.

## Key terms

| Term | Meaning |
| --- | --- |
| TTL | Time for which a DNS answer may ordinarily remain cached. |
| Authority | A name server responsible for answering from the data for a particular zone. |
| Reference identity | Service identity the client expects to authenticate. |
| HTTP status | Protocol-level result from the responder for a particular request. |

## Self-test

1. Which local lookup might use no DNS server? 2. In the trace, when does A expire? 3. What evidence would show that TCP completed? 4. When checking a certificate, where does the expected hostname come from? 5. Why does a 404 help narrow the diagnosis? 6. What should an acceptance test check after status?

<details><summary>Answer key</summary>

1. A lookup satisfied from a hosts entry or local cache. 2. At time 60 s. 3. A successful connect call for the endpoint, or evidence of a completed handshake. 4. From the client's intended service, typically the URL hostname. 5. It records an HTTP response after the underlying exchange. 6. The headers and body needed to verify the application's contract.

</details>

## On one page

Choose a single request. Record its intended name, resolved address, connection outcome, identity check, HTTP status and expected business value. Diagnose the earliest boundary where observations diverge from expectations.

**Next:** [Observe the four boundaries on a local service](../labs/LAB4_Locate_The_Failing_Layer.md).
