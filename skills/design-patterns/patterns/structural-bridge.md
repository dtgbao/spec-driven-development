---
title: Bridge
category: structural
impact: LOW
popularity: 1
complexity: 3
tags: abstraction, implementation, platform, dimension
---

# Bridge

Split a large class into two hierarchies, abstraction and implementation, that change independently.

## What problems does it solve?

- A class varies in two dimensions, for example shape and color.
- Inheritance then needs one subclass for each combination.
- The number of subclasses grows very fast.

## When to use it?

- A large class has several variants of one function, for example several database servers.
- A class must grow in independent dimensions.
- You must switch implementations at run time.

## How to use it?

1. Find the independent dimensions, for example GUI and operating system.
2. Define the client operations in the base abstraction.
3. Define the basic operations in the implementation interface.
4. Make one concrete implementation for each platform.
5. Keep an implementation reference in the abstraction, and delegate to it.
6. Extend the abstraction for each variant of high-level logic.
7. The client passes an implementation to the constructor of the abstraction.

## Pseudocode

```text
interface Color:                   // implementation
    method fill(shapeName)

class Red implements Color: ...
class Blue implements Color: ...

class Shape:                       // abstraction
    protected field color: Color   // the bridge
    constructor Shape(color): this.color = color
    abstract method draw()

class Circle extends Shape:
    method draw(): color.fill("circle")

// client
new Circle(new Red()).draw()
```

## Pros and cons

- Pro: Classes and applications become platform-independent.
- Pro: Client code sees only high-level abstractions.
- Pro: Abstractions and implementations grow independently.
- Con: A highly cohesive class becomes more complex.

## Relations with other patterns

- [Adapter](structural-adapter.md): Adapter repairs an existing application. Bridge is a design decision made early.
- [State](behavioral-state.md): Similar structure, different intent.
- [Strategy](behavioral-strategy.md): Similar structure, different intent.
- [Abstract Factory](creational-abstract-factory.md): It creates only the valid pairs of abstraction and implementation.
- [Builder](creational-builder.md): The director is the abstraction. The builders are the implementations.

## References

- https://refactoring.guru/design-patterns/bridge
- https://refactoring.guru/design-patterns/bridge/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
