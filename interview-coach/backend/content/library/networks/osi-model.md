---
title: "OSI Model"
area: networks
order: 1
skills: [networks]
summary: "Seven conceptual layers that separate networking responsibilities."
related:
  - {kind: library, ref: networks/tcp-ip, label: TCP/IP model}
self_check:
  - q: "At which OSI layer does a router operate, and a switch?"
    a: "A router works at layer 3 (network) using IP addresses. A traditional switch works at layer 2 (data link) using MAC addresses."
  - q: "What is encapsulation?"
    a: "Each layer wraps the data from the layer above with its own header (and sometimes trailer) as it moves down; the receiver strips them in reverse order."
---
## Overview
The OSI model describes networking as seven layers, each providing services to the one above. It is a teaching and troubleshooting reference; real protocol stacks follow the simpler TCP/IP model.

## Explanation
| # | Layer | Role | Examples / unit |
|---|---|---|---|
| 7 | Application | Services used by programs | HTTP, DNS, SMTP |
| 6 | Presentation | Encoding, compression, encryption | TLS (partly), JSON/UTF-8 |
| 5 | Session | Dialogue and session management | RPC sessions |
| 4 | Transport | End-to-end delivery, ports | TCP, UDP (segments) |
| 3 | Network | Logical addressing and routing | IP (packets), ICMP |
| 2 | Data link | Hop-to-hop delivery on one link | Ethernet, Wi-Fi, MAC (frames) |
| 1 | Physical | Bits on the medium | cables, radio, signals |

Each layer talks logically to the same layer on the peer and physically to its neighbours. This lets you replace Wi-Fi with Ethernet without touching HTTP.

## Example
Loading a web page: the browser creates an HTTP request (7), TLS encrypts it, TCP splits it into segments with port numbers (4), IP adds source and destination addresses (3), Ethernet or Wi-Fi adds MAC addresses (2), and the NIC sends signals (1).

## Common interview question
"What happens when you type a URL and press Enter?" Walk the layers: DNS lookup, TCP handshake, TLS handshake, HTTP request, server response, rendering. Naming the layer for each step shows structure.

## Common mistake
Claiming the Internet implements all seven OSI layers as separate protocols. TCP/IP merges the top three into one application layer.
