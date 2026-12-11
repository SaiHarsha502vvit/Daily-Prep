> [B4-NET syllabus](../README.md) · [Lab 1](../labs/LAB1_Link_Budget.md)

# L01. Frames, bits and delay

| | |
| --- | --- |
| **Why this matters** | A 400-byte application payload uses more than 400 byte times on an Ethernet link. Derive the difference before explaining capture sizes or a slow transfer. |
| **Learning outcomes** | Draw encapsulation in order, calculate a frame's byte cost, and distinguish rates, delays and payload utilisation. |
| **Time and route** | Core 35 min · Switching and capture notes 15 min · Practice 25 min. |
| **Verified on** | Windows 11 and Python 3.13.14. The numbers below are checked by Lab 1. Fibre speed and fixed header lengths are assumptions of the exercise. |

## Before you start

One byte is eight bits. Use decimal SI rates here, so 1 Gbit/s means 1,000,000,000 bits/s. A microsecond is one millionth of a second. Read from the application outward when you build a packet. Read from the frame inward when identifying what the receiver will interpret.

## The big picture

Imagine that a service has 400 bytes to send. On a simple Ethernet link, the network stack wraps those bytes so the receiving host knows which conversation and protocol they belong to. The link adds its own addressing and error-detection information. Once the bytes are ready, the transmitter takes time to place them on the medium. The signal also takes time to reach the receiver. These are two delays with different inputs.

```mermaid
flowchart LR
  A["400 application bytes"] -->|TCP adds ports and sequence information| T["TCP segment"]
  T -->|IPv4 adds network addresses| I["IPv4 packet"]
  I -->|Ethernet adds link header and FCS| E["Ethernet frame"]
  E -->|The link carries signals| R["Receiver"]
```

**How to read this diagram.** Each arrow encloses the previous data in the next layer. The Ethernet frame is addressed over one local link. The IP packet names the network-layer destination. The receiver uses fields at one layer to decide which higher-layer processing comes next.

## Work the budget from the inside out

Take an established connection carrying 400 application bytes over untagged Ethernet II. Use IPv4 without options and a TCP header without options. Ignore other packets and use one data segment. Predict the frame length before opening the trace. Which bytes are outside the usual frame length?

<details><summary>Worked trace</summary>

| Step | Added bytes or byte times | Running total |
| --- | ---: | ---: |
| Write application data | 400 bytes | 400 bytes |
| Add the TCP header | 20 bytes | 420 segment bytes |
| Add the IPv4 header | 20 bytes | 440 packet bytes |
| Add Ethernet header and frame check sequence | 14 + 4 bytes | 458 frame bytes |
| Transmit preamble and start frame delimiter before the frame | 8 bytes | 466 serialized bytes |
| Allow the following interframe gap | 12 byte times | 478 byte times of occupancy |

The gap is idle time measured in byte times. If you ask when the last bit of the frame arrives, count the 466 serialized bytes. If you ask how soon frames of this size can start in succession, use the 478-byte-time duration. Software capture length can differ from the 458-byte frame size. The capture point might omit the frame check sequence, for example.

</details>

## Derive the delays and utilisation

The transmitter places 3,728 bits on the link. At one billion bits per second, that is 3.728 microseconds from first transmitted bit to the end of the frame. Use an illustrative 400-metre path with propagation speed 200,000,000 m/s. The propagation delay is 2 microseconds for each bit. The first bit begins arriving after about 2 microseconds. The frame finishes arriving after about 5.728 microseconds when measured from the beginning of transmission. Queuing and processing take additional time when present.

| Quantity | Calculation | Result |
| --- | --- | ---: |
| Serialization | 466 × 8 ÷ 1,000,000,000 s | 3.728 μs |
| Propagation | 400 ÷ 200,000,000 s | 2 μs |
| Time until another identical frame can start | 478 × 8 ÷ 1,000,000,000 s | 3.824 μs |
| Payload fraction of ideal repeated transmissions | 400 ÷ 478 | About 83.68% |

The fraction is a bound for this sequence of frames at the sending link. TCP acknowledgements, other traffic, TLS, congestion or a slower next link can affect measured application throughput. A store-and-forward switch receives the frame before forwarding it, and adds a second serialization and propagation step. If both links have these same parameters, the no-queue, no-processing estimate is 11.456 microseconds. A cut-through device can begin forwarding before the complete frame arrives.

## Practice

1. Replace 400 payload bytes with six. Find the transmitted size. Then add one payload byte and predict the change.
2. Keep the original frame and distance, but set the rate to 100 Mbit/s. Find the arrival time of the final bit.

<details><summary>Worked answers</summary>

1. The frame has 58 bytes before application data and padding. Six bytes reach the 64-byte minimum exactly. With the eight bytes of preamble and delimiter it serializes 72 bytes. A seventh payload byte increases the frame to 65 bytes and the serialized size to 73. With five payload bytes the Ethernet padding would supply the missing byte.
2. Serialization is 37.28 microseconds. Propagation remains 2 microseconds at the stated speed and distance. The final bit arrives about 39.28 microseconds after transmission began.

</details>

## Common misconceptions

- Megabits per second measure a rate. To find a delay, divide a number of bits by that rate.
- A link may be idle for the gap even when another frame is already waiting. The gap belongs in utilisation calculations for sustained sends.
- TLS changes the data that TCP carries. If an exercise adds TLS overhead, state the record framing assumptions and count the TLS bytes inside the transport payload.

## Key terms

| Term | Meaning here |
| --- | --- |
| Encapsulation | A layer wraps its data with the metadata needed by its peer. |
| FCS | Frame check sequence used to detect transmission errors. |
| Serialization | Time to transmit all the frame's bits at the link rate. |
| Propagation | Time for signal energy to travel across the path. |
| Goodput | Rate of useful application data delivered at the measurement boundary. |

## Self-test

1. Which header identifies source and destination TCP ports?
2. For an empty TCP data segment in this model, how much padding is in the frame?
3. If the bit rate doubles and the fibre stays fixed, what happens to serialization and propagation?
4. Which byte count goes into the smallest start-to-start spacing for the 400-byte example?
5. Where would you put the second Ethernet header in a two-link path through an IP router?
6. Why can a header-aware packet capture and a physical-link budget show different sizes?

<details><summary>Answer key</summary>

1. The TCP header. 2. Six bytes. 3. Serialization halves and propagation is unchanged. 4. Use 478 byte times including the gap. 5. On the second link the router wraps the IP packet in a new frame appropriate to that link. 6. A capture observes a particular software or hardware boundary, and may omit link items that still consume time.

</details>

## On one page

Start at the application payload. Account for each header where the layer adds it. Specify the timing interval, then choose serialized bits or medium occupancy. Use bits divided by rate for serialization and distance divided by speed for propagation.

**Next:** [Build the Lab 1 link-budget functions](../labs/LAB1_Link_Budget.md).
