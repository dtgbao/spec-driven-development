---
title: Decorator
category: structural
impact: MEDIUM
popularity: 2
complexity: 2
tags: wrapper, runtime behavior, layers
---

# Decorator

Add behavior to an object at run time. Put the object inside wrapper objects.

## What problems does it solve?

- A notifier must send by email, SMS, Slack, or any combination.
- A subclass for each combination makes too many classes.
- Inheritance is static and usually allows only one parent.

## When to use it?

- You must add behavior at run time without changes to client code.
- Inheritance is awkward or impossible, for example with a `final` class.

## How to use it?

1. Separate the primary component from the optional layers.
2. Declare a component interface with the common methods.
3. Make the concrete component with the base behavior.
4. Make a base decorator that holds a component and delegates to it.
5. Make concrete decorators. Each adds work before or after the delegation.
6. The client composes the stack.

## Pseudocode

```text
interface Notifier:
    method send(message)

class EmailNotifier implements Notifier: ...

class BaseDecorator implements Notifier:
    protected field wrappee: Notifier
    method send(message): wrappee.send(message)

class SmsDecorator extends BaseDecorator:
    method send(message):
        sendSms(message)
        super.send(message)

// client composes the stack
notifier = new EmailNotifier()
if user.wantsSms: notifier = new SmsDecorator(notifier)
notifier.send("Fire!")
```

## Pros and cons

- Pro: You extend behavior without a new subclass.
- Pro: You add or remove behavior at run time.
- Pro: You combine behaviors with several wrappers.
- Pro: A large class splits into small classes.
- Con: It is difficult to remove one wrapper from the stack.
- Con: Behavior can depend on the order of the stack.
- Con: The setup code of the layers can be difficult to read.

## Relations with other patterns

- [Adapter](structural-adapter.md): Adapter changes the interface. Decorator keeps it and allows recursion.
- [Proxy](structural-proxy.md): Similar structure. A proxy usually controls the life cycle of its service; the client composes decorators.
- [Composite](structural-composite.md): A decorator has one child and adds behavior. A composite combines many children.
- [Chain of Responsibility](behavioral-chain-of-responsibility.md): Similar structure. A handler can stop the request; a decorator must not.
- [Strategy](behavioral-strategy.md): Decorator changes the skin of an object. Strategy changes the inside.
- [Prototype](creational-prototype.md): Clone decorated structures instead of a new construction.

## References

- https://refactoring.guru/design-patterns/decorator
- https://refactoring.guru/design-patterns/decorator/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
