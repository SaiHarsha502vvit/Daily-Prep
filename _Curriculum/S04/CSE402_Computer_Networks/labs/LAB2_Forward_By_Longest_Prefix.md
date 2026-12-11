> [B4-NET syllabus](../README.md) · [Lesson 2](../lectures/L02_Links_Prefixes_And_Routing.md)

# Lab 2. Forward by longest prefix

Allow 75–90 minutes. Use Python 3.10 or later. The program models one forwarding decision in memory and uses the documentation prefixes listed in the checker. Run the commands from `labs/`.

1. In [the fixture](lab2/check_lab.py), find every route that matches `198.51.100.70`. Predict the winner. Repeat for `198.51.100.128` and for an IPv6 destination without a matching route.
2. Copy [the starter](lab2/forwarding.py) to your workspace. Given a destination and a list of `(prefix, hop)` pairs, return the hop for the longest matching prefix. Return `None` when the list contains no eligible prefix. All input entries are valid and the table has at most one entry per prefix.
3. Run `python lab2/check_lab.py PATH_TO_YOUR_COPY`. All seven checks should pass. Add a manual case with the destination `198.51.100.127`, the final address inside the `/26`. Explain the next result at `.128`.
4. Draw the outgoing Ethernet destination for the selected route in the first case. State which IPv4 address ARP resolves and which destination stays in the IP header.

Submit a trace of the included or excluded routes (3 points), working code that passes the table-order and family checks (4), and an explanation of the link and IP destinations including their addresses (3).

<details><summary>Reference and reasoning</summary>

Run `python lab2/check_lab.py lab2/reference/forwarding.py` to check the [reference](lab2/reference/forwarding.py). The `/26` covers last-octet values 64 through 127. At `.128` that route no longer matches, and the `/24` wins. For `.70`, the outgoing Ethernet frame needs the link address of gateway `192.0.2.3`. The IP destination remains `198.51.100.70`.

</details>
