---
title: "TCP vs UDP"
area: networks
order: 6
skills: [networks]
summary: "Reliable ordered streams versus lightweight datagrams, and the TCP handshake."
related:
  - {kind: design, ref: realtime-chat, label: Real-time chat design}
self_check:
  - q: "Walk through the TCP three-way handshake."
    a: "Client sends SYN with an initial sequence number; server replies SYN-ACK acknowledging it and sending its own sequence number; client sends ACK. The connection is then established."
  - q: "Why do video calls often use UDP?"
    a: "Late data is useless in real time. UDP avoids retransmission delays and head-of-line blocking; the application tolerates some loss or adds its own light recovery."
---
## Overview
Both run on top of IP and use ports. **TCP** gives a reliable, ordered byte stream; **UDP** sends independent datagrams with no guarantees.

## Explanation
| | TCP | UDP |
|---|---|---|
| Connection | handshake, stateful | connectionless |
| Reliability | acknowledgements, retransmission | none |
| Ordering | in order | not guaranteed |
| Flow / congestion control | yes | none (application's job) |
| Overhead | higher (20+ byte header) | 8 byte header |
| Typical use | web, email, file transfer, SSH | DNS, streaming, games, VoIP, QUIC |

TCP mechanics: **sequence numbers and ACKs** detect loss; **sliding window** limits unacknowledged data (flow control by the receiver's window); **congestion control** (slow start, congestion avoidance, fast retransmit) slows down when packets are lost; **connection teardown** uses FIN/ACK exchanges and a TIME_WAIT state. QUIC (used by HTTP/3) rebuilds reliability and encryption over UDP to avoid TCP's head-of-line blocking and speed up connection setup.

## Example
A DNS query fits in one datagram, so UDP avoids the handshake cost of three extra packets. A file download needs every byte in order, so TCP's reliability is worth its overhead.

## Common interview question
"When would you choose UDP?" When low latency matters more than perfect delivery or when the application provides its own reliability (real-time media, game state, DNS, custom protocols).

## Common mistake
Calling UDP "unreliable so bad". It is a deliberate building block; QUIC builds a reliable protocol on it.
