---
title: "REST APIs"
area: networks
order: 7
skills: [networks, system-design]
summary: "Designing resource-oriented HTTP APIs: URLs, methods, statelessness, idempotency and versioning."
related:
  - {kind: library, ref: networks/http, label: HTTP}
  - {kind: design, ref: notification-platform, label: Notification platform design}
self_check:
  - q: "What does a REST API mean by 'stateless'?"
    a: "Each request carries all the information the server needs (such as an auth token); the server keeps no client session state between requests, which makes horizontal scaling easy."
  - q: "Why are idempotent endpoints valuable?"
    a: "Clients and networks retry on timeouts. If repeating the same request has the same effect as sending it once, retries are safe (PUT, DELETE, or POST with an idempotency key)."
---
## Overview
REST is an architectural style where an API exposes **resources** (nouns) at URLs and clients manipulate them with standard HTTP methods and representations (usually JSON).

## Explanation
- **Resource naming**: `/students/12/enrollments` (plural nouns, hierarchy), not `/getStudent?id=12`.
- **Methods map to intent**: GET reads, POST creates, PUT replaces, PATCH updates partially, DELETE removes. Return meaningful status codes (201 with a `Location` header on create, 204 on delete, 409 on conflict, 422 on validation error).
- **Statelessness, cacheability, uniform interface** are core constraints.
- **Pagination** (`limit`/`cursor`), filtering and sorting through query parameters; cursor pagination is stable under inserts, offset pagination is simpler but slow for deep pages.
- **Versioning**: `/v1/...` or a header, so clients are not broken by changes.
- **Security**: authenticate (tokens, OAuth), authorise per resource, validate input, rate limit, use HTTPS.
- **Alternatives**: GraphQL (client chooses fields; one endpoint), gRPC (binary, contract-first, streaming) fit different needs.

## Example
```
POST /orders            -> 201 Created, Location: /orders/981
GET  /orders/981        -> 200 {"id":981,"status":"PENDING"}
PATCH /orders/981       -> 200 (partial update)
DELETE /orders/981      -> 204
```

## Common interview question
"Design the API for a to-do app." Name resources, endpoints, request/response bodies, status codes, auth and pagination; mention idempotency for create.

## Common mistake
Putting verbs and actions in URLs for plain CRUD, and returning 200 with an error message in the body instead of the right status code.
