# State

**Category:** Behavioral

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

## Relations with other patterns

- [Strategy](strategy.md): State extends Strategy. States can know each other and change the context; strategies cannot.
- [Bridge](bridge.md): Similar structure with composition, different problem.
- [Adapter](adapter.md): Somewhat similar structure, different problem.

## References

- https://refactoring.guru/design-patterns/state
- https://refactoring.guru/design-patterns/catalog
