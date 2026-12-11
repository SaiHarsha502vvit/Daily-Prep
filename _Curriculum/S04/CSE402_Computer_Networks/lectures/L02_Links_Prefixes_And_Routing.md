> [B4-NET syllabus](../README.md) · [Lab 2](../labs/LAB2_Forward_By_Longest_Prefix.md)

# L02. Links, prefixes and routes

| | |
| --- | --- |
| **Why this matters** | A host can send a frame toward a gateway while keeping a faraway IP address in the packet. Use that distinction to explain where a request goes at the next hop. |
| **Learning outcomes** | Match network prefixes, identify the IPv4 address a host resolves with ARP, and derive a forwarding entry from a simple routing graph. |
| **Time and route** | Prefix, frame and ARP 40 min · Route computation 20 min · Practice 25 min. |
| **Verified on** | Python 3.13.14 checked the longest-prefix cases in Lab 2. The route graph is a worked mathematical model. |

## Before you start

Read the [encapsulation trace](L01_Frames_Bits_And_Delay.md). A switch forwards frames using Ethernet addresses. A router chooses an outgoing link and next hop using destination IP information. In the examples, assume Ethernet links and distinct routes of each prefix length.

## The big picture

A route says what to do for a group of destination addresses. The host first decides which route matches best. This decision tells it which neighbour should get the frame. For an IPv4 neighbour on Ethernet, ARP can supply the neighbour's link address. The receiving router removes the old frame and builds a new one for its outgoing link. The remote IP destination stays in the packet across those hops in ordinary routing without address translation.

```mermaid
flowchart LR
  D["IPv4 destination"] -->|Choose longest matching prefix| R["Forwarding entry"]
  R -->|Use gateway or on-link destination| N["Next-hop IPv4 address"]
  N -->|Look up neighbour or request with ARP| M["Next-hop MAC address"]
  M -->|Place in outgoing frame| F["Frame carrying the IP packet"]
```

**How to read this diagram.** Choose a network-layer next hop first. Resolve that hop on the outgoing link. Keeping the faraway destination in the packet lets later routers make their own forwarding decisions.

## Predict the next hop

On the lab host, IPv4 packets to `198.51.100.70` match several rows.

| Prefix | Hop | Match for `.70` |
| --- | --- | --- |
| `0.0.0.0/0` | `192.0.2.1` | Every IPv4 address matches. |
| `192.0.2.0/24` | On-link | The first 24 bits differ. |
| `198.51.100.0/24` | `192.0.2.2` | The first 24 bits match. |
| `198.51.100.64/26` | `192.0.2.3` | The first 26 bits match. |

In the last octet, 64 is binary `01000000` and 70 is `01000110`. Their leading two bits agree. The `/26` group has six free bits and covers 64 through 127. Predict what changes when the destination moves from `.127` to `.128`.

<details><summary>Boundary result</summary>

`.127` is still in the group for longest-prefix matching. `.128` begins with `10`, so only the containing destination `/24` and the default match. The router selects the `/24`. This exercise models prefix membership only. Whether an address may be assigned to an interface or used as a unicast destination is a separate question.

</details>

### What the link does next

For `.70`, the selected next hop is `192.0.2.3`. If the host lacks a usable neighbour entry, it can ask on the local Ethernet link for the MAC address associated with `192.0.2.3`. The frame's destination will be the gateway's MAC address. Its IPv4 destination stays `198.51.100.70`. The switch learns which port a source MAC address was observed on and uses its forwarding table for the destination MAC. It may flood an unknown unicast within the VLAN. The router uses its own forwarding table, decrements IPv4 TTL on forwarding and constructs an outgoing frame for the next link. IPv6 also uses prefix matching and a hop limit. IPv6 neighbour discovery uses ICMPv6 instead of ARP.

### Where a route comes from

Forwarding uses an existing table. Routing obtains the information to build one. Imagine a link-state router A receives a graph of its area, with costs A–B = 2, A–C = 6, B–C = 1, B–D = 5 and C–D = 2. Link costs are nonnegative. Dijkstra's algorithm can settle the closest tentative router next.

| Settle | Best tentative remaining distances from A |
| --- | --- |
| A at 0 | B = 2, C = 6, D = ∞ |
| B at 2 | C = 3 via B, D = 7 via B |
| C at 3 | D = 5 via B then C |
| D at 5 | All vertices settled. |

If D advertises a destination prefix in this model, A can reach it through next hop B. A distance-vector approach instead learns distance estimates from neighbours. Interdomain routing makes policy choices about routes between autonomous systems, so shortest internal graph cost does not explain every route.

## Practice

1. Send to `192.0.2.77`. Which address needs a MAC lookup?
2. Increase C–D to 7 in the graph. What is the new shortest path from A to D and its total cost?

<details><summary>Worked answers</summary>

1. The on-link route wins. The neighbour to resolve is `192.0.2.77` itself.
2. Through B then C the cost becomes 2 + 1 + 7 = 10. A–B–D costs 2 + 5 = 7 and becomes the best path. A still forwards to B but later hops change.

</details>

## Common misconceptions

- The default route is eligible for every address in its family. It wins only when no more specific eligible route matches.
- ARP stays on the local link. For a remote destination, look up the gateway, then send it a frame containing the original destination IP.
- Route selection considers routing policy and cost when building the table. Longest-prefix matching explains which installed prefix the forwarding step chooses.

## Key terms

| Term | Meaning |
| --- | --- |
| Prefix length | Number of leading address bits fixed by the network prefix. |
| On-link | Reachable directly on the outgoing link without an IP gateway. |
| Next hop | Neighbour that should receive this transmission. |
| Forwarding table | Installed information used to choose what to do with a packet. |
| Link-state routing | Routers use information about topology and costs to compute paths. |

## Self-test

1. Which of `/20` and `/24` wins if both match?
2. What does a `/0` route match?
3. Which address is in the outgoing Ethernet destination field for a remote IPv4 host?
4. Why does a switch not need to know the remote IP destination for basic Ethernet forwarding?
5. Why does IPv4 TTL decrease on forwarding?
6. Which part of the graph trace may change the route installed at A?

<details><summary>Answer key</summary>

1. The `/24`. 2. All addresses in that family. 3. The next hop's MAC address. 4. Ethernet forwarding uses the destination MAC address. 5. The packet has a bounded number of hops even if the route loops. 6. The shortest-path calculation determines the preferred path and its first hop in this model.

</details>

## On one page

Find the longest matching prefix. Use its route to choose the next hop and outgoing link. Resolve the neighbour on that link before sending the frame. Use the routing graph or peer information to explain where the table entry came from.

**Next:** [Implement the Lab 2 forwarding decision](../labs/LAB2_Forward_By_Longest_Prefix.md).
