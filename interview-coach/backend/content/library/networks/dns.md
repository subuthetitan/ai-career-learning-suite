---
title: "DNS"
area: networks
order: 4
skills: [networks]
summary: "The distributed naming system that turns domain names into IP addresses."
related:
  - {kind: design, ref: url-shortener, label: URL shortener design}
self_check:
  - q: "Describe recursive versus iterative DNS resolution."
    a: "In recursive resolution the resolver does all the work for the client, querying others until it has the answer. In iterative resolution a server returns a referral and the asker follows it to the next server itself. A client usually asks a recursive resolver, which iterates through root, TLD and authoritative servers."
  - q: "Why is a TTL on DNS records important?"
    a: "It tells caches how long they may reuse an answer. Short TTLs allow faster changes and failover; long TTLs reduce lookup load and latency."
---
## Overview
DNS is a hierarchical, distributed database that maps names (`www.example.org`) to records such as IP addresses. It is heavily cached at every level.

## Explanation
- **Hierarchy**: root servers -> top-level domain (TLD) servers (`.org`) -> authoritative servers for the zone.
- **Resolution** of `www.example.org`: check browser and OS cache; ask the configured *recursive resolver*; on a miss the resolver asks a root server (referral to `.org`), then the TLD server (referral to example.org's name server), then the authoritative server which returns the answer. The resolver caches it for the record's TTL.
- **Record types**: A (IPv4), AAAA (IPv6), CNAME (alias to another name), MX (mail), NS (name servers), TXT (verification, SPF), SOA (zone metadata), PTR (reverse lookup).
- **Transport**: mostly UDP port 53, TCP for large responses and zone transfers; DNS over HTTPS/TLS encrypts queries.
- **Uses in system design**: DNS-based load balancing and geo routing return different IPs by client location; failover relies on short TTLs (but some clients ignore them).
- **Security**: cache poisoning is mitigated by DNSSEC and randomised ports/ids.

## Example
`dig example.org A` shows the A records and TTL; running it twice shows the TTL counting down on a caching resolver.

## Common interview question
"What happens if the DNS server is down?" Resolvers try secondary servers; cached answers may keep working until TTL expiry; otherwise name lookups fail even though the destination servers are healthy.

## Common mistake
Saying DNS always involves root servers. Cached TLD and authoritative referrals make root queries rare.
