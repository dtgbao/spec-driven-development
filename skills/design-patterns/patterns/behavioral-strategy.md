---
title: Strategy
category: behavioral
impact: CRITICAL
popularity: 3
complexity: 1
tags: algorithm, interchangeable, runtime switch, conditional
---

# Strategy

Put each algorithm of a family in its own class. Make them interchangeable.

## What problems does it solve?

- One class contains many variants of an algorithm, for example route planners.
- The class grows with each variant.
- A change to one variant can break others and causes merge conflicts.

## When to use it?

- You switch algorithm variants at run time.
- Similar classes differ only in one behavior.
- You want to separate business logic from algorithm details.
- A large conditional selects the variant.

## How to use it?

1. Find the algorithm that changes often.
2. Declare a common strategy interface.
3. Move each variant into its own class.
4. Give the context a strategy field and a setter.
5. The client selects the strategy.

For a few simple variants, plain functions are enough.

## Pseudocode

```text
interface RouteStrategy:
    method buildRoute(origin, destination): list of Point

class RoadStrategy implements RouteStrategy: ...
class WalkingStrategy implements RouteStrategy: ...

class Navigator:                       // context
    private field strategy: RouteStrategy

    method setStrategy(s): strategy = s
    method showRoute(a, b):
        render(strategy.buildRoute(a, b))

// client
navigator.setStrategy(new WalkingStrategy())
navigator.showRoute(home, museum)
```

## Pros and cons

- Pro: You swap algorithms at run time.
- Pro: Algorithm details are separate from the code that uses them.
- Pro: Composition replaces inheritance.
- Pro: New strategies need no change to the context.
- Con: It is too much for two or three algorithms that seldom change.
- Con: Clients must know the differences between strategies.
- Con: Plain functions can do the same job with fewer classes.

## Relations with other patterns

- [State](behavioral-state.md): An extension of Strategy. States can know each other; strategies are independent.
- [Command](behavioral-command.md): Command makes an operation an object. Strategy swaps ways to do one thing.
- [Decorator](structural-decorator.md): Decorator changes the skin of an object. Strategy changes the inside.
- [Template Method](behavioral-template-method.md): Template Method uses inheritance and is static. Strategy uses composition and works at run time.
- [Bridge](structural-bridge.md): Similar structure, different problem.
- [Adapter](structural-adapter.md): Somewhat similar structure, different problem.

## References

- https://refactoring.guru/design-patterns/strategy
- https://refactoring.guru/design-patterns/strategy/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
