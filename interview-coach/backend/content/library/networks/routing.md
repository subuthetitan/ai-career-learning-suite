---
title: "Routing"
area: networks
order: 5
skills: [networks]
summary: "How routers pick paths: forwarding tables, distance-vector, link-state and BGP."
related:
  - {kind: algorithm, ref: dijkstra, label: Dijkstra visualiser}
self_check:
  - q: "What is the difference between routing and forwarding?"
    a: "Routing builds the routing table by computing paths (control plane). Forwarding is moving each packet to the next hop using that table (data plane)."
  - q: "How does link-state routing find shortest paths?"
    a: "Each router floods its links to all routers, so everyone has the full topology map and runs Dijkstra's algorithm locally to compute shortest paths."
---
## Overview
Routers connect networks and forward IP packets hop by hop toward the destination. Each router uses a **forwarding table** and applies **longest-prefix match** to pick the next hop.

## Explanation
- **Longest-prefix match**: with routes 10.0.0.0/8 and 10.1.0.0/16, a packet to 10.1.2.3 uses the /16 route because it is the most specific.
- **Distance-vector** (RIP): routers share their distance tables with neighbours (Bellman-Ford). Simple but converges slowly and can suffer count-to-infinity.
- **Link-state** (OSPF): routers flood link information and each runs Dijkstra on the full graph. Faster convergence, more memory and CPU.
- **Inter-domain routing**: **BGP** exchanges reachability between autonomous systems (ISPs, large organisations) using policies, not just shortest paths. BGP mistakes can misroute or black-hole traffic.
- **Default route** (0.0.0.0/0) sends everything unknown to an upstream router.
- **TTL** field decrements per hop so looping packets are eventually dropped; `traceroute` exploits this.

## Example
Table: 192.168.1.0/24 -> eth0; 10.0.0.0/8 -> 10.0.0.1; 0.0.0.0/0 -> 203.0.113.1. A packet to 8.8.8.8 matches only the default route and goes to 203.0.113.1.

## Common interview question
"Intra-AS versus inter-AS routing?" Inside an AS the operator chooses one protocol (OSPF) optimising metrics; between ASes BGP applies business and policy decisions.

## Common mistake
Thinking the source determines the full path. In IP routing each router decides only the next hop.
