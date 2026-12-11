> [B4-NET syllabus](../README.md) · [Lesson 1](../lectures/L01_Frames_Bits_And_Delay.md)

# Lab 1. Build a link budget before measuring

Allow 60–90 minutes. Use Python 3.10 or later. No network interface, capture permissions, or external service is needed. Run commands from this `labs/` folder.

1. Draw the frame boundaries for a 400-byte TCP payload on untagged Ethernet with standard 20-byte IPv4 and TCP headers. Predict the frame bytes, serialized bytes and medium occupancy including the following gap.
2. Copy [the starter](lab1/link_budget.py) to your workspace. Implement both functions. For a payload of zero bytes, first count the headers. Then decide how much Ethernet padding the frame needs. Preserve the starter's input checks.
3. Run `python lab1/check_lab.py PATH_TO_YOUR_COPY`. Replace `PATH_TO_YOUR_COPY` with your source path. The output should end with `Ran 5 tests` (the elapsed time varies) and `OK`.
4. Explain why the 400-metre path in the exercise is a propagation model. Compare one link at 1 Gbit/s with the same link at 100 Mbit/s. Report which delay changes, by what factor, and which inputs you held fixed.

| Submission | What earns credit |
| --- | --- |
| Trace and units | 3 points for distinguishing logical payload, frame size, transmitted size and byte times. |
| Implementation | 4 points for passing the checker including padding boundaries and oversize input. |
| Interpretation | 3 points for the predicted rate change and a stated assumption about propagation. |

<details><summary>Reference and independent check</summary>

Use `python lab1/check_lab.py lab1/reference/link_budget.py` to check the [reference implementation](lab1/reference/link_budget.py). Given 466 serialized bytes, there are 3,728 bits. At 1 Gbit/s they take 3.728 microseconds to serialize. At 100 Mbit/s the same bits take 37.28 microseconds. Propagation stays at 2 microseconds because the distance and speed are unchanged. The 12 byte times after the frame affect how soon the sender can transmit the next frame.

</details>
