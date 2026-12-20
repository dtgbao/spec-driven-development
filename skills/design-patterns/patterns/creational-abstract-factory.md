---
title: Abstract Factory
category: creational
impact: HIGH
popularity: 3
complexity: 2
tags: creation, product family, variant
---

# Abstract Factory

Create families of related objects without their concrete classes.

## What problems does it solve?

- You have a product family: `Chair`, `Sofa`, `CoffeeTable`.
- The family has variants: Modern, Victorian, ArtDeco.
- Objects from one variant must match each other.
- New products or variants must not change existing code.

## When to use it?

- The code works with several families of related products.
- The code must not depend on their concrete classes.
- A class has many factory methods that hide its main job.

## How to use it?

1. Make a matrix of product types and variants.
2. Declare one interface for each product type.
3. Declare the factory interface with one creation method for each product type.
4. Make one concrete factory for each variant.
5. Select the factory at start-up from the configuration or the environment.
6. Replace direct constructor calls with factory calls.

## Pseudocode

```text
interface FurnitureFactory:
    method createChair(): Chair
    method createSofa(): Sofa

class ModernFactory implements FurnitureFactory:
    method createChair(): return new ModernChair()
    method createSofa():  return new ModernSofa()

class VictorianFactory implements FurnitureFactory:
    method createChair(): return new VictorianChair()
    method createSofa():  return new VictorianSofa()

// client knows only the interfaces
function furnish(factory: FurnitureFactory):
    room.add(factory.createChair())
    room.add(factory.createSofa())
```

## Pros and cons

- Pro: Products from one factory always match.
- Pro: Client code is not coupled to concrete products.
- Pro: Creation code is in one place.
- Pro: New variants do not break client code.
- Con: Many new interfaces and classes make the code more complex.

## Relations with other patterns

- [Factory Method](creational-factory-method.md): The usual start point. Abstract Factory is often a set of factory methods.
- [Prototype](creational-prototype.md): You can compose the factory methods with prototypes instead.
- [Builder](creational-builder.md): Builder makes one complex object step by step. Abstract Factory returns each product at once.
- [Facade](structural-facade.md): An alternative if you only want to hide how subsystem objects are created.
- [Bridge](structural-bridge.md): The factory can create only the pairs of abstraction and implementation that work together.
- [Singleton](creational-singleton.md): A factory can be a singleton.

## References

- https://refactoring.guru/design-patterns/abstract-factory
- https://refactoring.guru/design-patterns/abstract-factory/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
