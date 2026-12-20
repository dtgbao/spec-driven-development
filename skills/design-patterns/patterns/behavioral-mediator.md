---
title: Mediator
category: behavioral
impact: MEDIUM
popularity: 2
complexity: 2
tags: coupling, coordination, components
---

# Mediator

Stop direct communication between objects. They talk only through a mediator object.

## What problems does it solve?

- Form controls depend on each other, for example a checkbox that shows a field.
- The relations become a tangle.
- You cannot reuse one control in another form.

## When to use it?

- Tight coupling makes classes hard to change.
- You cannot reuse a component because it depends on others.
- You make many subclasses only to change how components cooperate.

## How to use it?

1. Find a group of coupled classes.
2. Declare a mediator interface, usually one `notify` method.
3. Make a concrete mediator that holds the components.
4. Give each component a reference to the mediator.
5. Components notify the mediator and do not call each other.
6. Keep the mediator small. It can become a "god object".

## Pseudocode

```text
interface Mediator:
    method notify(sender, event)

class Component:
    field dialog: Mediator

class Checkbox extends Component:
    method check():
        checked = true
        dialog.notify(this, "check")

class ProfileDialog implements Mediator:
    field hasDog: Checkbox
    field dogName: TextBox

    method notify(sender, event):
        if sender == hasDog and event == "check":
            dogName.visible = hasDog.checked
```

## Pros and cons

- Pro: Communication between components is in one place.
- Pro: New mediators need no change to components.
- Pro: Components have less coupling.
- Pro: Components are easier to reuse.
- Con: A mediator can become a god object.

## Relations with other patterns

- [Chain of Responsibility](behavioral-chain-of-responsibility.md): It passes a request along a chain.
- [Command](behavioral-command.md): It connects senders to receivers in one direction.
- [Observer](behavioral-observer.md): Observer makes dynamic one-way links. Mediator removes mutual dependencies. A mediator can use Observer.
- [Facade](structural-facade.md): Both organize classes. A facade adds no function, and its subsystem does not know it.

## References

- https://refactoring.guru/design-patterns/mediator
- https://refactoring.guru/design-patterns/mediator/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
