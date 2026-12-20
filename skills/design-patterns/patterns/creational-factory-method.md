---
title: Factory Method
category: creational
impact: CRITICAL
popularity: 3
complexity: 1
tags: creation, subclass, framework extension
---

# Factory Method

A superclass declares a method that creates objects. Subclasses change the type of the created object.

## What problems does it solve?

- The code depends on one concrete class, for example `Truck`.
- A new type, for example `Ship`, forces changes in many places.
- Conditionals on the class of each object spread through the code.

## When to use it?

- You do not know the exact types of the objects before run time.
- Users of your library or framework must replace internal components.
- You want to reuse expensive objects, for example database connections, instead of new ones.

## How to use it?

1. Give all products one interface.
2. Add a factory method to the creator. Its return type is that interface.
3. Replace each constructor call with a call to the factory method.
4. Make one creator subclass for each product type. Override the factory method.
5. For many product types, pass a parameter to the method instead.
6. Make the base method abstract if it becomes empty.

## Pseudocode

```text
class Logistics:
    abstract method createTransport(): Transport

    method planDelivery():
        transport = this.createTransport()
        transport.deliver()

class RoadLogistics extends Logistics:
    method createTransport(): return new Truck()

class SeaLogistics extends Logistics:
    method createTransport(): return new Ship()

// client
logistics = (config.mode == "road") ? new RoadLogistics() : new SeaLogistics()
logistics.planDelivery()
```

## Pros and cons

- Pro: The creator is not coupled to concrete products.
- Pro: Product creation code is in one place.
- Pro: New product types do not break client code.
- Con: Each product type needs a new creator subclass.

## Relations with other patterns

- [Abstract Factory](creational-abstract-factory.md): Designs often start with Factory Method and later move to Abstract Factory. Abstract Factory often uses a set of factory methods.
- [Builder](creational-builder.md): A more flexible and more complex alternative.
- [Prototype](creational-prototype.md): It needs no inheritance, but cloned objects need complex setup. Factory Method needs no such setup.
- [Iterator](behavioral-iterator.md): Collection subclasses can return the iterator that fits them.
- [Template Method](behavioral-template-method.md): Factory Method is a special case of it. It can also be one step of a template method.

## References

- https://refactoring.guru/design-patterns/factory-method
- https://refactoring.guru/design-patterns/factory-method/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
