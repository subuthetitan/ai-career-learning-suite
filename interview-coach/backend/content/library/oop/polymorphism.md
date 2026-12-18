---
title: "Polymorphism"
area: oop
order: 4
skills: [oop]
summary: "One interface, many forms: compile-time overloading and run-time overriding."
related:
  - {kind: library, ref: oop/inheritance, label: Inheritance}
self_check:
  - q: "Differentiate method overloading and overriding."
    a: "Overloading: same method name with different parameter lists in one class, resolved at compile time. Overriding: a subclass provides its own implementation of an inherited method with the same signature, resolved at run time by the object's actual type."
  - q: "How does dynamic dispatch work in languages like Java or C++?"
    a: "Each object of a class with virtual methods holds a reference to a virtual table; the call goes through the table to the implementation for the object's actual class."
---
## Overview
Polymorphism lets one piece of code work with objects of different types through a shared interface, each responding in its own way.

## Explanation
- **Compile-time (static)**: method overloading and operator overloading, plus generics. The compiler chooses the version.
- **Run-time (dynamic)**: a base-type reference calls an overridden method and the runtime picks the subclass version (virtual dispatch).
- **Duck typing** (Python, JavaScript): any object with the right methods works; no declared inheritance needed.
- **Benefit**: new behaviour can be added by writing a new class, without modifying code that uses the interface (open/closed principle). It removes long `if type == ...` chains.
- **Pitfalls**: calling overridable methods from a constructor can run subclass code before the subclass is initialised (Java, C++ differ); static methods and fields are not dispatched dynamically.

## Example
```python
class Shape:
    def area(self): raise NotImplementedError
class Circle(Shape):
    def __init__(self, r): self.r = r
    def area(self): return 3.14159 * self.r ** 2
class Rect(Shape):
    def __init__(self, w, h): self.w, self.h = w, h
    def area(self): return self.w * self.h

total = sum(s.area() for s in [Circle(1), Rect(2, 3)])   # one loop, many types
```

## Common interview question
"What is the output?" questions on overriding versus overloading with a base-type reference; explain that overload resolution uses the declared (static) type while overriding uses the runtime type.

## Common mistake
Thinking overloading is run-time polymorphism. Which overload is called is fixed at compile time from the argument types.
