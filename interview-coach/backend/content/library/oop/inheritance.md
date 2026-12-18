---
title: "Inheritance"
area: oop
order: 2
skills: [oop]
summary: "Reusing and specialising a class, and why composition is often preferred."
related:
  - {kind: library, ref: oop/polymorphism, label: Polymorphism}
self_check:
  - q: "What is the diamond problem and how do languages address it?"
    a: "When a class inherits from two classes that share a common base, it is ambiguous which version of a member is used. C++ uses virtual inheritance; Python uses the C3 method resolution order; Java avoids it by disallowing multiple class inheritance (interfaces only, with explicit resolution of default methods)."
  - q: "What does 'favour composition over inheritance' mean?"
    a: "Build behaviour by holding references to other objects (has-a) rather than extending classes (is-a), since inheritance couples subclasses tightly to parent implementation details."
---
## Overview
Inheritance lets a subclass acquire the fields and methods of a superclass and add or override behaviour. It models an **is-a** relationship (a `Dog` is an `Animal`).

## Explanation
- **Types**: single, multilevel, hierarchical; multiple inheritance (C++, Python) has ambiguity risks.
- **Constructors** run from the base class down; the subclass constructor should initialise the base part first.
- **Overriding** replaces a method with a more specific one; the signature must match, and `super` lets you reuse the parent's version.
- **Liskov Substitution Principle**: code that works with the base type must work with any subtype. A `Square` that extends `Rectangle` and breaks independent width/height changes violates it.
- **Costs**: tight coupling, fragile base class problem (changes to the parent break children), deep hierarchies that are hard to read.
- **Composition** (has-a) is more flexible: a `Car` has an `Engine`; swap the engine without changing `Car`'s class hierarchy.
- **Abstract classes** share partial implementation and force subclasses to complete the rest.

## Example
```python
class Notifier:
    def send(self, msg): raise NotImplementedError

class EmailNotifier(Notifier):
    def send(self, msg): print("email:", msg)

class Alert:
    def __init__(self, notifier: Notifier):   # composition: any Notifier works
        self.notifier = notifier
```

## Common interview question
"When would you not use inheritance?" When the relationship is not truly is-a, when you only want to reuse code, or when subclasses would need to disable inherited behaviour.

## Common mistake
Using inheritance purely for code reuse, producing hierarchies where a subclass is not a valid substitute for its parent.
