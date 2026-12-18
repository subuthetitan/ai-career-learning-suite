---
title: "SOLID Principles"
area: oop
order: 6
skills: [oop]
summary: "Five design guidelines for maintainable object-oriented code."
related:
  - {kind: library, ref: oop/interfaces, label: Interfaces}
self_check:
  - q: "Explain the Open/Closed Principle with an example."
    a: "Code should be open for extension but closed for modification. For instance, add a new discount type by writing a new class that implements a Discount interface instead of editing an if-else chain in the checkout code."
  - q: "Which principle does it violate when a class has a method that throws 'not supported' for inherited behaviour?"
    a: "The Liskov Substitution Principle: the subtype cannot be used wherever the base type is expected without surprising the caller."
---
## Overview
SOLID is a set of five guidelines that help keep object-oriented code easy to change. They are heuristics, not laws; apply them where change is likely.

## Explanation
- **S, Single Responsibility**: a class should have one reason to change. A class that parses a file, calculates grades and emails results has three.
- **O, Open/Closed**: extend behaviour by adding code (new subclasses or strategies), not by editing tested code.
- **L, Liskov Substitution**: subtypes must be usable wherever the base type is expected without breaking correctness (do not strengthen preconditions or weaken postconditions).
- **I, Interface Segregation**: many small, focused interfaces beat one large one; clients should not depend on methods they do not use.
- **D, Dependency Inversion**: depend on abstractions, not concretions; high-level policy should not import low-level detail. Dependency injection supplies the concrete object from outside.

## Example
Before: `OrderService` creates `new MySqlDatabase()` inside itself and mixes tax rules with persistence (violates S and D). After: `OrderService(repo: OrderRepository, tax: TaxPolicy)` receives collaborators, so tests can pass fakes and new tax rules require only a new `TaxPolicy` implementation.

## Common interview question
"Which SOLID principle does this code violate?" Practise spotting: a giant `switch` on type (O), a `Bird` with `fly()` that `Penguin` cannot honour (L), a fat `Machine` interface with `print/scan/fax` forcing empty methods (I).

## Common mistake
Applying the principles dogmatically and creating many tiny classes for code that will never change. Judge by the cost of future change.
