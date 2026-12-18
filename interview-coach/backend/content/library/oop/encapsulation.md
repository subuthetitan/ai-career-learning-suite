---
title: "Encapsulation"
area: oop
order: 1
skills: [oop]
summary: "Bundle data with the methods that guard it, and hide the internals."
related:
  - {kind: interview, ref: technical, label: Technical mock interview}
self_check:
  - q: "How does encapsulation differ from abstraction?"
    a: "Encapsulation is about protecting and bundling state behind an interface (how it is hidden). Abstraction is about exposing only the essential behaviour and ignoring irrelevant detail (what is shown)."
  - q: "Why is a public mutable field usually a poor design?"
    a: "Any code can put the object in an invalid state and you cannot change the representation later without breaking users. Methods can validate and maintain invariants."
---
## Overview
Encapsulation keeps an object's internal state private and exposes a small public interface. The class is responsible for keeping its own **invariants** (rules that must always hold) true.

## Explanation
- Use access modifiers (`private`, `protected`, `public`; in Python a leading underscore by convention) to restrict direct access.
- Provide behaviour (`withdraw(amount)`) rather than raw setters (`setBalance`), so rules live in one place.
- Benefits: change the internal representation without affecting callers, validation in one place, easier testing and reasoning.
- Immutability is a strong form: objects that cannot change after construction are safe to share between threads.
- Beware of leaking internals: returning a reference to an internal mutable list lets callers modify it; return a copy or a read-only view.

## Example
```python
class Account:
    def __init__(self, balance=0):
        self._balance = balance            # internal state

    def withdraw(self, amount):
        if amount <= 0 or amount > self._balance:
            raise ValueError("invalid withdrawal")
        self._balance -= amount            # invariant: balance never negative

    @property
    def balance(self):                      # read-only view
        return self._balance
```

## Common interview question
"Why use getters and setters instead of public fields?" Because they let you add validation, logging, lazy computation or a different internal representation later; better still, expose behaviour, not just data.

## Common mistake
Generating a getter and setter for every field. That exposes the state again and only appears encapsulated.
