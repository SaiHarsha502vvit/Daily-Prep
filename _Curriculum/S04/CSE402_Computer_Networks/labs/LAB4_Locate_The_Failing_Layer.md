> [B4-NET syllabus](../README.md) · [Lesson 4](../lectures/L04_Names_Identity_And_HTTP.md)

# Lab 4. Locate the failing layer

Allow 75 minutes. Use Python 3.10 or later with TLS 1.3 support and OpenSSL 1.1.1 or later on `PATH`. Run `openssl version` to check the command is visible. The lab service listens on IPv4 loopback and uses a fresh certificate trusted only by its test client. Run commands from `labs/`.

1. Predict whether the application receives an HTTP status when the client reaches TCP but cannot verify the service identity.
2. Run `python lab4/observe_service.py`. The output must distinguish name resolution, a refused connection, an identity mismatch, a verified TLS connection and two HTTP responses. The final line is `RESULT: ALL PASS`.
3. Trace the call that verifies `other.test`. Identify the actual socket address, the reference name, the presented name, and the evidence that distinguishes it from a refused TCP connection.
4. Copy the script to your workspace. Give `/health` the same response as `/ready`, add it to the expected results, and run the checks. Confirm that the other cases still yield the same outcomes.

| Evidence | Points |
| --- | ---: |
| Prediction with an explanation of where the failed identity check ends the exchange | 3 |
| Transcript and a trace of the three different kinds of name or address | 4 |
| Passing rerun with an additional route and an independent check of the unchanged routes | 3 |

<details><summary>Expected result</summary>

```text
Name: localhost resolves to IPv4 loopback
TCP: refused connection to a bound but unlistened port
TLS: TCP connected but the presented certificate did not match other.test
TLS: certificate verified for localhost using TLSv1.3
HTTP: /missing -> 404 missing
HTTP: /ready -> 200 ready
RESULT: ALL PASS
```

The name in the trusted fixture is `localhost`, and the socket connects to `127.0.0.1`. The unsuccessful TLS client asks to authenticate `other.test` over that same socket. It gets a certificate verification exception before there is an HTTP request. The `404` is proof of an application response for that probe, so it belongs to a later boundary.

</details>
