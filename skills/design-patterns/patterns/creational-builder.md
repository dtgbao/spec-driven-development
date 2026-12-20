---
title: Builder
category: creational
impact: HIGH
popularity: 3
complexity: 2
tags: creation, constructor, configuration, step by step
---

# Builder

Construct a complex object step by step. The same steps can produce different representations.

## What problems does it solve?

- A constructor has many parameters, and most calls use only a few.
- A subclass for each configuration makes too many classes.
- Setup code for complex objects spreads through the client code.

## When to use it?

- You want to remove a "telescoping constructor".
- You want different representations of one product, for example a stone house and a wooden house.
- You build Composite trees or other complex objects, possibly with recursive or deferred steps.

## How to use it?

1. Define the construction steps that all representations share.
2. Declare the steps in a builder interface.
3. Make one concrete builder for each representation. Add a method that returns the result.
4. Optionally, make a director that runs the steps in a fixed order.
5. The client creates the builder and gives it to the director.
6. Get the result from the builder. Use the director only if all products share one interface.

## Pseudocode

```text
interface HouseBuilder:
    method reset()
    method buildWalls(count)
    method buildDoors(count)
    method buildPool()

class StoneHouseBuilder implements HouseBuilder:
    field house
    // each step adds one stone part to house
    method getResult(): return house

class Director:
    method buildLuxuryHouse(builder: HouseBuilder):
        builder.reset()
        builder.buildWalls(4)
        builder.buildDoors(2)
        builder.buildPool()

// client
builder = new StoneHouseBuilder()
new Director().buildLuxuryHouse(builder)
house = builder.getResult()
```

## Pros and cons

- Pro: You can build step by step, defer steps or run steps recursively.
- Pro: The same steps build different representations.
- Pro: Complex construction is separate from business logic.
- Con: Many new classes make the code more complex.

## Relations with other patterns

- [Factory Method](creational-factory-method.md): Designs often start there and later move to Builder.
- [Abstract Factory](creational-abstract-factory.md): It returns a product at once. Builder lets you run more steps first.
- [Composite](structural-composite.md): Recursive builder steps can build a Composite tree.
- [Bridge](structural-bridge.md): The director is the abstraction. The builders are the implementations.
- [Singleton](creational-singleton.md): A builder can be a singleton.

## References

- https://refactoring.guru/design-patterns/builder
- https://refactoring.guru/design-patterns/builder/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
