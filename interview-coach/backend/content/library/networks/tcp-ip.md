---
title: "TCP/IP Model and IP Addressing"
area: networks
order: 2
skills: [networks]
summary: "The four-layer Internet stack, IP addresses, subnets and NAT."
related:
  - {kind: library, ref: networks/tcp-vs-udp, label: TCP vs UDP}
self_check:
  - q: "How many usable host addresses are in a /24 IPv4 network?"
    a: "254. A /24 has 8 host bits, giving 256 addresses, minus the network address and the broadcast address."
  - q: "What problem does NAT solve?"
    a: "It lets many devices with private addresses share one public IPv4 address by rewriting addresses and ports at the router, easing IPv4 address exhaustion."
---
## Overview
The TCP/IP model has four layers: **link**, **internet** (IP), **transport** (TCP/UDP) and **application**. It describes how the real Internet works.

## Explanation
- **IPv4** uses 32-bit addresses (such as 192.168.1.10); **IPv6** uses 128 bits to solve exhaustion.
- **CIDR notation** `a.b.c.d/n`: the first `n` bits identify the network and the rest identify hosts. `/24` is 255.255.255.0.
- **Private ranges** (RFC 1918): 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 are not routable on the public Internet.
- **Subnetting** splits a network into smaller ones to organise and limit broadcast domains.
- **ARP** maps an IP address to a MAC address on the local link; **DHCP** hands out addresses automatically; **ICMP** carries diagnostics (ping, traceroute).
- **Ports** (16-bit) identify the application on a host; an endpoint is (IP, port), and a connection is identified by the four-tuple of source and destination IP and port.
- **MTU and fragmentation**: the largest packet a link carries; larger packets are fragmented or the sender uses path MTU discovery.

## Example
Network 192.168.10.0/26 has 6 host bits: 64 addresses, 62 usable (192.168.10.1 to .62), broadcast .63. The next subnet starts at .64.

## Common interview question
"Difference between a MAC address and an IP address?" A MAC identifies a network interface on the local link and is not hierarchical; an IP address is logical, hierarchical, and used for routing across networks.

## Common mistake
Forgetting to subtract network and broadcast addresses when counting usable hosts.
