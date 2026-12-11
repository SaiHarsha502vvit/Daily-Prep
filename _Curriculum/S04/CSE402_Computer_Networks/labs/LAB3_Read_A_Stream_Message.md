> [B4-NET syllabus](../README.md) · [Lesson 3](../lectures/L03_Connections_Streams_And_Acknowledgements.md)

# Lab 3. Reassemble messages from a stream

Allow 90 minutes. Use Python 3.10 or later and run the commands from `labs/`. Each message has a two-byte unsigned big-endian length, then that many bytes. Accept lengths from 0 through 1,024. A `read(n)` may return any positive number of bytes up to `n`. An empty byte string means the stream has ended.

1. On paper, split `00 05 48 45 4c 4c 4f` into its length and message. Predict how many reads are needed if the reader returns at most one byte per call.
2. Copy [the starter](lab3/read_message.py) and implement `read_message(read)`. Read the two-byte header to completion, reject excess length with `ValueError`, then read exactly the payload. If the stream closes with a partly read header or payload, or before a new header starts, raise `EOFError` for this one-message API.
3. Run `python lab3/check_lab.py PATH_TO_YOUR_COPY`. The five tests should pass. Compare the case with delayed one-byte reads to the case with concatenated messages.
4. Add a handwritten test for `00 01 41 00 01 42`. Show the two return values and trace why the first read stops before the second header.

Submit the trace (3 points), implementation (5), and explanation of why the application chooses message boundaries (2).

<details><summary>Reference and result</summary>

The [reference](lab3/reference/read_message.py) reads only the number of bytes still needed. Run `python lab3/check_lab.py lab3/reference/read_message.py` for the five tests. A one-byte reader needs two calls for the length and five calls for the payload. The additional fixture returns `b'A'` then `b'B'`. Each header identifies the number of payload bytes for that call alone.

</details>
