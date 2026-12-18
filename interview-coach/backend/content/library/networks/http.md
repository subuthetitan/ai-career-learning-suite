---
title: "HTTP and HTTPS"
area: networks
order: 3
skills: [networks]
summary: "The request-response protocol of the web: methods, status codes, headers, caching and TLS."
related:
  - {kind: library, ref: networks/rest, label: REST}
self_check:
  - q: "What does it mean that HTTP is stateless and how are sessions kept?"
    a: "The server treats each request independently without remembering earlier ones. Sessions are built with cookies or tokens that the client sends with each request."
  - q: "What is the difference between PUT and PATCH?"
    a: "PUT replaces the whole resource with the supplied representation and is idempotent. PATCH applies a partial modification."
---
## Overview
HTTP is an application-layer protocol where a client sends a request (method, path, headers, optional body) and a server returns a response (status code, headers, body).

## Explanation
- **Methods**: GET (read, safe), POST (create/process, not idempotent), PUT (replace, idempotent), PATCH (partial update), DELETE (idempotent), HEAD, OPTIONS.
- **Status classes**: 1xx informational, 2xx success (200, 201, 204), 3xx redirect (301 permanent, 302/307 temporary, 304 not modified), 4xx client error (400, 401 unauthenticated, 403 forbidden, 404, 409, 429 rate limited), 5xx server error (500, 502, 503, 504).
- **Headers**: `Content-Type`, `Authorization`, `Cache-Control`, `ETag`, `Set-Cookie`, `CORS` headers.
- **Caching**: `Cache-Control: max-age`, validation with `ETag`/`If-None-Match` returns 304 with no body.
- **Versions**: HTTP/1.1 (persistent connections, but head-of-line blocking), HTTP/2 (multiplexed streams over one TCP connection, header compression), HTTP/3 (over QUIC/UDP, avoids TCP-level head-of-line blocking).
- **HTTPS** is HTTP over TLS: the handshake authenticates the server through a certificate chain, negotiates keys, and then encrypts traffic, giving confidentiality, integrity and server authentication.

## Example
```
GET /api/courses/42 HTTP/1.1
Host: example.org
Accept: application/json

HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: max-age=60
```

## Common interview question
"401 vs 403?" 401: the request lacks valid credentials (who are you?). 403: credentials are valid but not permitted (you may not do this).

## Common mistake
Using GET for operations that change state; GET must be safe because browsers, crawlers and caches may repeat it freely.
