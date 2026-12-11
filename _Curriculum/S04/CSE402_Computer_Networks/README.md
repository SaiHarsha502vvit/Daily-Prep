> [Programme](../../PROGRAMME.md) · Term B4 · [B3-OS](../CSE401_Operating_Systems/README.md)

# B4-NET. Computer networks and distributed systems

| | |
| --- | --- |
| **Programme ID** | B4-NET (course folder CSE402) |
| **Model** | [TUM IN0010](https://www.net.in.tum.de/teaching/ss26/grnvs.html), a six-credit course with lectures, tutorials, programming and practical exercises and a 90-minute written exam. |
| **Prerequisites** | B1-PROG and B3-OS. Be able to run a command, read a process exit status and explain how an operating system represents an open file or socket. Review the graph vocabulary from B2-ADS before routing. |
| **Environment** | Python 3.10 or later. Labs 1–3 and 5 use the standard library. Lab 4 and the project need Python TLS 1.3 support and an OpenSSL 1.1.1 or later command on PATH to create a temporary loopback certificate. |
| **Status** | Complete. See the verification record below for runnable checks and their scope. |

A request to a service crosses several boundaries. If it fails, test the most specific claim you can make at each boundary. Learn to derive what should happen, then use a small experiment to see which part behaves differently.

## Outcomes

1. Trace encapsulation and quantify serialization, propagation and link utilisation under stated assumptions.
2. Apply Ethernet forwarding, address resolution and longest-prefix matching to a path. Explain how routing supplies forwarding information.
3. Derive transport sequence and acknowledgement numbers, and handle partial application reads on a TCP stream.
4. Distinguish name resolution, connection, TLS and HTTP outcomes using observations from the corresponding layer.
5. Design a request and retry protocol that protects a stated invariant when the server commits but the client receives no reply.

## Course sequence

| Weeks | Topic | Work | Hours |
| --- | --- | --- | ---: |
| 1–2 | Signals, frames and delay | [Lesson 1](lectures/L01_Frames_Bits_And_Delay.md) and [Lab 1](labs/LAB1_Link_Budget.md). Count bytes and separate transmitting the frame from propagating its bits. | 22 |
| 3–5 | Ethernet, IP and routing | [Lesson 2](lectures/L02_Links_Prefixes_And_Routing.md) and [Lab 2](labs/LAB2_Forward_By_Longest_Prefix.md). Compute the next hop for overlapping prefixes, then trace the outgoing frame. | 34 |
| 6–8 | TCP and UDP | [Lesson 3](lectures/L03_Connections_Streams_And_Acknowledgements.md) and [Lab 3](labs/LAB3_Read_A_Stream_Message.md). Trace the handshake and reconstruct messages under different read sizes. | 34 |
| 9–11 | DNS, TLS, HTTP and diagnosis | [Lesson 4](lectures/L04_Names_Identity_And_HTTP.md) and [Lab 4](labs/LAB4_Locate_The_Failing_Layer.md). Separate connection refusal, a failed identity check, and HTTP responses on loopback. | 34 |
| 12–13 | Distributed requests and failures | [Lesson 5](lectures/L05_Remote_Requests_And_Retries.md) and [Lab 5](labs/LAB5_Recover_A_Lost_Reply.md). Recover a booking receipt after a lost reply and verify the stock invariant. | 28 |
| 14–15 | Project and final exam | Submit the [release qualification project](project/PROJECT_Qualify_A_Release.md) with its [rubric](project/RUBRIC.md) and take the [90-minute exam](exam/EXAM.md). | 28 |

The assessment is 30% labs and homework, 30% a diagnosis project, and 40% a written exam. Do [Sheet 1](exercises/SHEET1_Path_And_Transport.md) after Lesson 3 and [Sheet 2](exercises/SHEET2_Diagnosis_And_Delivery.md) after Lesson 5. Each has six problems and worked answers. Submit the derivations before opening the solutions. Preserve the commands and observations that support each lab conclusion. The hours budget includes independent problems, lab investigation and assessment preparation.

## Verification

On Windows with CPython 3.13, the lab references passed. The graders rejected missing frame spacing, first-match routing, single-read framing, a readiness body of `starting` and a booking update committed before its receipt. The project checks exercised a loopback TLS service, including a wrong certificate identity, truncated body, stale release and malformed JSON. The [answer checker](exam/check_answers.py) reproduced the numerical homework and exam results. The protocol timelines and wire budgets state their modelling assumptions. Lab 5 models a lost reply at the application boundary and tests concurrency with two SQLite connections.

## Reading and references

- Link framing and latency. Start with [networking fundamentals](../../../22_DevOps/04_Networking_Complete.md), especially media, switches and the relationship between layers.
- Forwarding. Read [RFC 826 on ARP](https://www.rfc-editor.org/rfc/rfc826.html), [RFC 4632 §5.1 on routing aggregation and forwarding](https://www.rfc-editor.org/rfc/rfc4632.html#section-5.1) and [RFC 8200 §3 on the IPv6 header](https://www.rfc-editor.org/rfc/rfc8200.html#section-3).
- Transport. Read [RFC 9293 §3.3 on sequence numbers](https://www.rfc-editor.org/rfc/rfc9293.html#section-3.3) and §3.5 on connections.
- Application protocols. Use [RFC 1034 §4.3.2 for name server behaviour](https://www.rfc-editor.org/rfc/rfc1034.html#section-4.3.2), [RFC 8446 §2 for TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html#section-2) and [RFC 9110 §9.2.2 for HTTP idempotency](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2).
- Continue to [network diagnosis in DevOps](../../../22_DevOps/15_Network_Debugging.md) after the protocol units.
- The [historical CSE402 page](reference/previous_course_notes_2026-12.md) preserves the previous syllabus and examples.
