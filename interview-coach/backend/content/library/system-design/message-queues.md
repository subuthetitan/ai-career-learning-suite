---
title: "Message Queues"
area: system-design
order: 5
skills: [system-design]
summary: "Decouple producers from consumers, absorb bursts, and process work asynchronously and reliably."
related:
  - {kind: design, ref: notification-platform, label: Notification platform scenario}
self_check:
  - q: "What is the difference between at-least-once and exactly-once delivery in practice?"
    a: "At-least-once may deliver a message more than once after retries, so consumers must be idempotent. True exactly-once across systems is hard; it is usually achieved as at-least-once plus idempotent processing or deduplication."
  - q: "What is a dead-letter queue?"
    a: "A separate queue where messages that repeatedly fail processing are moved so they do not block the main queue and can be inspected and replayed."
---
## Overview
A message queue (or log such as Kafka) sits between services: producers publish messages, consumers process them later. The producer does not wait for the work to finish.

## Explanation
- **Benefits**: absorbs traffic spikes (buffer), isolates failures (a slow email provider does not slow checkout), allows independent scaling of consumers, and enables retries.
- **Models**: *work queue* (each message to one worker; competing consumers) versus *publish-subscribe* (each message to every subscriber group).
- **Delivery semantics**: at-most-once (may lose), at-least-once (may duplicate; most common), exactly-once (needs idempotency or transactions).
- **Idempotency**: store a message id or use natural keys so reprocessing has no extra effect.
- **Ordering**: usually guaranteed only within a partition; route related messages (same user or conversation) to the same partition key.
- **Failure handling**: acknowledge after successful processing, retry with exponential backoff, cap retries, then send to a dead-letter queue.
- **Backpressure**: if consumers fall behind, queue length grows; monitor lag and scale consumers or shed load.
- **Costs**: eventual consistency, harder debugging, and another component to operate.

## Example
Placing an order writes the order to the database and publishes `OrderPlaced`. Workers send the confirmation email, update analytics and notify the warehouse independently; if the email service is down, only that consumer retries and orders still succeed.

## Common interview question
"A consumer crashes after processing but before acknowledging. What happens?" The message is redelivered, so the consumer must be idempotent.

## Common mistake
Using a queue where a simple synchronous call would do, or ignoring duplicates and ordering.
