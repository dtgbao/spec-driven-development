# Strategy

**Category:** Behavioral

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

## Relations with other patterns

- [State](state.md): An extension of Strategy. States can know each other; strategies are independent.
- [Command](command.md): Command makes an operation an object. Strategy swaps ways to do one thing.
- [Decorator](decorator.md): Decorator changes the skin of an object. Strategy changes the inside.
- [Template Method](template-method.md): Template Method uses inheritance and is static. Strategy uses composition and works at run time.
- [Bridge](bridge.md): Similar structure, different problem.
- [Adapter](adapter.md): Somewhat similar structure, different problem.

## References

- https://refactoring.guru/design-patterns/strategy
- https://refactoring.guru/design-patterns/catalog
