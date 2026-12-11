> [Syllabus](../README.md) · Lessons 1–3

# Sheet 1. Account for the path and the bytes

Allow 75 minutes. Show units and intermediate states. Each task is worth five points. Award three for the derivation and two for a correct result with assumptions.

1. **Frame budget.** Use untagged Ethernet, IPv4 and TCP with no options. A 100-byte application message fits in one segment. Find frame size, serialized bytes, and repeated-frame occupancy. Then find serialization delay at 100 Mbit/s.
2. **Two links.** The message traverses two identical links, with 3 μs propagation on each and a store-and-forward switch that adds 4 μs of processing. The switch waits for the entire frame. Find first-bit-to-final-bit delay. State where a busy outgoing link would affect the calculation.
3. **Forwarding.** An IPv4 table routes `203.0.113.0/24` via A, `203.0.113.128/26` via B, and everything else via C. Route destinations ending in 127, 128, 191 and 192. Describe the outgoing MAC and IP destinations when forwarding the packet for .128 without translation.
4. **TCP sequence space.** Client SYN uses sequence 90. The client later sends payload ranges of four and three bytes in that order. The second range arrives first. State the two byte ranges and the cumulative acknowledgements before and after the gap is filled. Assume the receiver keeps the out-of-order bytes.
5. **Framing.** The two-byte length-prefixed stream is `00 02 41 42 00 00 00 01 43`. Predict three application messages when every read returns one byte. A faulty implementation reads two bytes once for the length. Give the first observation that exposes the bug.
6. **Compare designs.** A team proposes using UDP for events that expire after 50 ms and for bookings that must survive retries. Identify a relevant difference in application requirements and one failure case that each design must address.

<details><summary>Worked solutions</summary>

1. The IPv4 and TCP headers add 40 bytes. Ethernet adds 14 header and four FCS bytes. Frame = 158 bytes, exceeding the minimum. Preamble and delimiter add eight, giving 166 serialized bytes. The following gap adds 12 byte times, giving 178 byte times between starts. Serialization is 166 × 8 / 100,000,000 s = 13.28 μs.
2. Each link contributes 13.28 + 3 μs. The total is 2 × 16.28 + 4 = 36.56 μs. Queuing can add time between receive/processing and availability of the outgoing link. The following interframe gap of an otherwise idle link is outside the isolated frame's completion interval.
3. The /26 fixes two more bits of the last octet and covers 128–191. The winners are A, B, B, A. On Ethernet the MAC destination is the MAC of the selected on-link next hop B. The IP destination remains 203.0.113.128. This is a prefix-membership exercise.
4. SYN consumes one position. Data occupy 91–94 and 95–97. Before 91–94 arrive, cumulative ACK stays at 91. After they arrive the first missing position is 98. Pure ACKs consume no sequence space.
5. The values are `AB`, an empty message, and `C`. The first one-byte read can yield only `00`. Interpreting that as a complete header produces an empty message and loses alignment. A correct reader continues until it has both header bytes, then reads the exact body length.
6. An old event may be less valuable than a newer one. Include a sequence number or timestamp and define late/lost event behaviour. For bookings the client needs a durable application outcome even after a lost reply. A stable operation ID and an atomic receipt can protect a retry under either transport. UDP would also need any delivery or ordering guarantees the application requires.

</details>
