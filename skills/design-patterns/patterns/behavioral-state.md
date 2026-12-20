---
title: State
category: behavioral
impact: MEDIUM
popularity: 2
complexity: 1
tags: state machine, transition, conditional
---

# State

An object changes its behavior when its internal state changes.

## What problems does it solve?

- A finite-state machine uses large `if` or `switch` blocks.
- Each new state changes conditionals in many methods.
- Example: a document is Draft, Moderation or Published.

## When to use it?

- Behavior depends on state, there are many states, and state code changes often.
- Massive conditionals on field values fill a class.
- Similar states and transitions duplicate code.

## How to use it?

1. Select the **context** class.
2. Declare a state interface for the state-specific methods.
3. Make one class for each state, and move its code there.
4. Add a state field and a setter to the context.
5. Replace conditionals with calls to the state object.
6. Change state from the context, a state, or the client.

## Pseudocode

```text
interface State:
    method publish(document)

class Draft implements State:
    method publish(document):
        document.setState(new Moderation())

class Moderation implements State:
    method publish(document):
        if document.user.isAdmin:
            document.setState(new Published())

class Published implements State:
    method publish(document): // do nothing

class Document:                        // context
    field state: State = new Draft()
    method setState(s): state = s
    method publish(): state.publish(this)
```

## Pros and cons

- Pro: Code for each state is in its own class.
- Pro: New states need no change to other states or the context.
- Pro: Large state conditionals go away.
- Con: It is too much for a machine with few states that seldom changes.

## Relations with other patterns

- [Strategy](behavioral-strategy.md): State extends Strategy. States can know each other and change the context; strategies cannot.
- [Bridge](structural-bridge.md): Similar structure with composition, different problem.
- [Adapter](structural-adapter.md): Somewhat similar structure, different problem.

## References

- https://refactoring.guru/design-patterns/state
- https://refactoring.guru/design-patterns/state/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
