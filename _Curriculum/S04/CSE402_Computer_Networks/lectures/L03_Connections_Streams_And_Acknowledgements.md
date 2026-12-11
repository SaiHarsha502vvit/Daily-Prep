> [B4-NET syllabus](../README.md) · [Lesson 2](L02_Links_Prefixes_And_Routing.md) · [Lab 3](../labs/LAB3_Read_A_Stream_Message.md)

# L03. Connections, byte streams and acknowledgements

| | |
| --- | --- |
| **Why this matters** | A program can send two messages and receive them in three reads. You need a way to recover message boundaries even when every TCP byte arrives correctly. |
| **Learning outcomes** | Derive sequence and acknowledgement numbers, reconstruct messages, and distinguish flow control from congestion control. |
| **Time and route** | Stream and handshake 40 min · Windows and congestion 15 min · Practice 25 min. |
| **Verified on** | Python 3.13.14. Lab 3 checks short read, combined messages, truncation and a real connected socket pair. Handshake sequence numbers are an explicit worked model. |

## Before you start

IP conveys packets to a destination on a best-effort basis. TCP and UDP add ports to deliver data to the appropriate transport endpoint. A local client commonly has a temporary source port and contacts the server's listening port. A TCP connection is distinguished at each host by its local and remote address and port.

## The big picture

TCP numbers bytes so both ends can keep track of which data has arrived. It can deliver an ordered stream to an application even if segments were lost and retransmitted. The receiver sees bytes it can read now. The application supplies its own message boundaries. UDP delivers individual datagrams and leaves delivery guarantees, ordering and retry policy to the protocols above it.

```mermaid
flowchart LR
  A["Sender creates two application messages"] -->|Write framed bytes| B["TCP sends a stream"]
  B -->|Byte ranges are received and acknowledged| C["Receive buffer"]
  C -->|Application requests bytes| D["Reader rebuilds messages"]
```

**How to read this diagram.** The left and right ends agree on the application framing. The middle links carry bytes. The receive calls can split or combine data regardless of how the sender grouped its writes.

## Predict the next byte

Let the client choose initial sequence number 1000 and the server choose 5000. These are illustrative values. A SYN consumes one position in sequence space. After the handshake, the client sends five payload bytes.

| Event | SEQ | ACK | What to read from it |
| --- | ---: | ---: | --- |
| Client SYN | 1000 | — | The client announces its starting sequence number. |
| Server SYN + ACK | 5000 | 1001 | The server expects the client's next position to be 1001. |
| Client ACK | 1001 | 5001 | The client expects 5001 from the server. A pure ACK consumes no sequence position. |
| Client data, five bytes | 1001 | 5001 | Byte positions 1001 through 1005 carry the data. |
| Server ACK | 5001 | 1006 | The next expected byte from the client is 1006. |

Predict the server's cumulative ACK if it gets bytes 1003–1005 before 1001–1002, with no other new data. Then suppose the gap is filled.

<details><summary>Answer and boundary</summary>

While the gap is open, the cumulative ACK stays at 1001 even if a TCP receiver buffers the later bytes. If the later bytes remain available when 1001–1002 arrive, the cumulative ACK advances to 1006. TCP may also carry selective acknowledgement information. These acknowledgements describe transport reception. You need an application reply or a later state check to establish that the server processed the request.

</details>

## Frame the application stream

For the lab, encode the body length in two bytes and then write the body. The sequence `00 05 48 45 4c 4c 4f` says the next five bytes form `HELLO`. A read can return the first length byte, two fragments of the payload, or all the available bytes depending on how you call it and what has arrived. Count remaining bytes on each read. Stop after the exact payload so the start of the next message remains available. A connection close before completion is a truncated message.

### Flow control and congestion control

| Control | What it protects | Signal or state |
| --- | --- | --- |
| Flow control | The receiving host's advertised buffer capacity | Receiver-advertised window, `rwnd` |
| Congestion control | The network path when offered traffic exceeds what it can carry | Sender's congestion window, `cwnd`, under the selected algorithm |
| Application framing | The receiving program's interpretation of the stream | Length field or other framing rule |

For a teaching estimate, assume a sustained 16,000-byte effective flight limit and an RTT of 40 ms. If the sender can replace each window's bytes after one RTT, the limit contributes a rate of 16,000 ÷ 0.040 = 400,000 bytes/s. This is a window-limited model with no losses or application stalls. The bottleneck link, delay feedback and protocol overhead can reduce achieved goodput.

## Practice

1. The client in the trace sends eight additional bytes just after the first five. What is the new cumulative ACK after contiguous reception?
2. `rwnd` is 32 KiB and `cwnd` is 8 KiB. Which is the tighter flight limit at this moment? How can that change?

<details><summary>Worked answers</summary>

1. The second range begins at 1006 and ends at 1013. The client expects acknowledgement 1014 for contiguous reception of both writes.
2. `cwnd` is smaller. If the path allows it to grow or the receiver advertises a smaller window, the effective limit can change. The sender also accounts for data already in flight.

</details>

## Common misconceptions

- A `sendall` call can finish before the peer's application has read anything. A later timeout leaves the caller with more than one possible outcome.
- Receive calls follow buffering and timing. A custom protocol must delimit each message even when it uses TCP.
- A large receive window can coexist with a small congestion window. The two mechanisms respond to different constraints.

## Key terms

| Term | Meaning |
| --- | --- |
| Sequence number | Position of data or a control flag in one side's stream. |
| Cumulative ACK | Next sequence position the receiver expects in order. |
| Retransmission | Sending a range again when transport decides it may be missing. |
| Framing | A rule for locating message boundaries. |
| RTT | Time for a signal or exchange to travel to the peer and back, measured at a stated boundary. |

## Self-test

1. After a SYN at sequence 80, what sequence number begins the first payload?
2. What does ACK 89 confirm if all earlier bytes were in order?
3. Why may one receive call return fewer bytes than requested?
4. What does a zero-length result indicate on the blocking stream used in Lab 3?
5. Which window is controlled by the receiver's available buffer?
6. Where should you add a check if you need proof that a booking was recorded?

<details><summary>Answer key</summary>

1. 81. 2. The next position expected is 89, so earlier contiguous positions were received. 3. Only part of the data may be available to return. 4. End of stream when the request was for a positive byte count. 5. The advertised receive window. 6. Use an application response or query the service's durable record.

</details>

## On one page

Use sequence positions to account for bytes in flight. Acknowledgements report contiguous receipt at the transport boundary. Use the protocol's framing rule to turn the byte stream into messages. Use application evidence to establish what the remote process did.

**Next:** [Implement the message reader in Lab 3](../labs/LAB3_Read_A_Stream_Message.md).
