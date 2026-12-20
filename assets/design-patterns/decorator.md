# Decorator

**Category:** Structural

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

## Relations with other patterns

- [Adapter](adapter.md): Adapter changes the interface. Decorator keeps it and allows recursion.
- [Proxy](proxy.md): Similar structure. A proxy usually controls the life cycle of its service; the client composes decorators.
- [Composite](composite.md): A decorator has one child and adds behavior. A composite combines many children.
- [Chain of Responsibility](chain-of-responsibility.md): Similar structure. A handler can stop the request; a decorator must not.
- [Strategy](strategy.md): Decorator changes the skin of an object. Strategy changes the inside.
- [Prototype](prototype.md): Clone decorated structures instead of a new construction.

## References

- https://refactoring.guru/design-patterns/decorator
- https://refactoring.guru/design-patterns/catalog
