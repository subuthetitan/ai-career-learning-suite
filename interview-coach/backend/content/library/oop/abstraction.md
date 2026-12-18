---
title: "Abstraction"
area: oop
order: 3
skills: [oop]
summary: "Expose what an object does, not how it does it."
related:
  - {kind: library, ref: oop/interfaces, label: Interfaces}
self_check:
  - q: "How is abstraction achieved in code?"
    a: "Through abstract classes and interfaces, and by designing small public APIs that hide implementation details so callers depend only on the contract."
  - q: "Give a real-world example of abstraction."
    a: "A car's steering wheel and pedals hide how the engine and transmission work; a driver uses the same controls for different car models."
---
## Overview
Abstraction means modelling only the essential characteristics relevant to the problem and hiding the rest. Callers work against a **contract** (what operations exist and what they promise), not a specific implementation.

## Explanation
- **Levels**: a `PaymentGateway` abstraction hides whether payment is done through Stripe, a bank API or a test double.
- **Abstract class**: may contain state and partial implementations and cannot be instantiated; subclasses fill in abstract methods.
- **Interface**: pure contract of operations (see the interfaces topic).
- **Benefits**: swap implementations, write tests with fakes, reduce coupling, let teams work in parallel.
- **Leaky abstractions**: when implementation details show through (performance, errors), callers start depending on them. Design contracts to state timing, ordering and failure behaviour that matters.
- Abstraction is also about naming and layering: a service layer hides the database; the database layer hides the SQL dialect.

## Example
```python
from abc import ABC, abstractmethod

class Storage(ABC):
    @abstractmethod
    def save(self, key: str, data: bytes) -> None: ...

class DiskStorage(Storage):
    def save(self, key, data): open(key, "wb").write(data)
```
Code that accepts a `Storage` does not care whether bytes land on disk or in the cloud.

## Common interview question
"Abstract class versus interface?" Abstract classes can hold state and shared code and model an is-a hierarchy; interfaces define capabilities that unrelated classes can share; a class can implement many interfaces but extend one class (in Java).

## Common mistake
Confusing abstraction with encapsulation, or over-abstracting by adding interfaces with only one implementation and no reason to vary.
