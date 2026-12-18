---
title: "Interfaces"
area: oop
order: 5
skills: [oop]
summary: "Contracts that unrelated classes can implement, enabling loose coupling and testing."
related:
  - {kind: library, ref: oop/solid, label: SOLID principles}
self_check:
  - q: "Why program to an interface rather than a concrete class?"
    a: "Callers depend only on the contract, so implementations can be swapped (production versus test double) without changing callers, which reduces coupling."
  - q: "Can an interface hold state?"
    a: "Not instance state in Java or C#; interfaces declare behaviour (and constants). Default methods can provide shared behaviour, but fields belong in classes."
---
## Overview
An interface is a named set of method signatures (a contract) with no commitment to how they are implemented. A class that implements the interface promises to provide all of them.

## Explanation
- A class can implement multiple interfaces, achieving a safe form of multiple inheritance of *type*.
- **Dependency inversion**: high-level code depends on an interface that low-level code implements, instead of depending directly on the low-level module.
- **Testing**: inject a fake implementation (for example an in-memory repository) in place of a database-backed one.
- **Marker and functional interfaces**: marker interfaces carry no methods (a tag); functional interfaces have a single method and pair well with lambdas.
- **Default methods** (Java 8+) let interfaces evolve without breaking implementers, but the diamond ambiguity must be resolved explicitly.
- In Python, `abc.ABC` or `typing.Protocol` (structural typing) express interfaces; in TypeScript, `interface` describes shapes structurally.

## Example
```java
interface Repository<T> {
    void save(T item);
    Optional<T> findById(long id);
}
class SqlUserRepository implements Repository<User> { /* ... */ }
class InMemoryUserRepository implements Repository<User> { /* used in tests */ }
```

## Common interview question
"Design a parking lot." Introduce interfaces for pricing strategy and payment so new rules can be added without editing existing classes.

## Common mistake
Creating an interface for every class by habit. Introduce one where there is a real second implementation, a testing need or a boundary between modules.
