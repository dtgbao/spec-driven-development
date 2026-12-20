---
title: Flyweight
category: structural
impact: LOW
popularity: 1
complexity: 3
tags: memory, shared state, many objects
---

# Flyweight

Fit more objects in RAM. Objects share the common parts of their state.

## What problems does it solve?

- A program creates a huge number of similar objects, for example game particles.
- Each object stores a copy of the same heavy data.
- The program runs out of RAM.

## When to use it?

Use it only if all of these are true:

- The program needs a huge number of similar objects.
- The objects use too much RAM.
- They contain duplicate state that they can share.

## How to use it?

1. Split the fields into **intrinsic** state (shared, constant) and **extrinsic** state (unique, contextual).
2. Keep only intrinsic state in the class. Make it immutable.
3. Pass extrinsic state to the methods as parameters.
4. Add a factory that returns an existing flyweight or creates one.
5. Keep extrinsic state in the client, or in small context objects.

## Pseudocode

```text
class ParticleType:                    // intrinsic, immutable
    field color, sprite
    method draw(canvas, x, y): ...

class ParticleFactory:
    static field cache: map

    static method get(color, sprite):
        key = (color, sprite)
        if key not in cache:
            cache[key] = new ParticleType(color, sprite)
        return cache[key]

class Particle:                        // extrinsic
    field x, y, speed
    field type: ParticleType
    method draw(canvas): type.draw(canvas, x, y)
```

## Pros and cons

- Pro: It saves a lot of RAM when there are many similar objects.
- Con: You can trade RAM for CPU when context data needs recalculation.
- Con: The code becomes much more complex.

## Relations with other patterns

- [Composite](structural-composite.md): Shared leaf nodes can be flyweights.
- [Facade](structural-facade.md): Flyweight makes many small objects. Facade makes one object for a subsystem.
- [Singleton](creational-singleton.md): A singleton is one object that can change. Flyweights are many and immutable.

## References

- https://refactoring.guru/design-patterns/flyweight
- https://refactoring.guru/design-patterns/flyweight/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
