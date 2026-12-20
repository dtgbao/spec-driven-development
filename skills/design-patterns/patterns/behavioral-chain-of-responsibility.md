---
title: Chain of Responsibility
category: behavioral
impact: MEDIUM
popularity: 2
complexity: 2
tags: handler, pipeline, middleware, sequence
---

# Chain of Responsibility

Pass a request along a chain of handlers. Each handler processes it, passes it on, or both.

## What problems does it solve?

- A request needs sequential checks, for example authentication, validation and caching.
- One large block of checks is hard to change.
- You cannot reuse some checks without copies.

## When to use it?

- The request types and their sequence are unknown before run time.
- Handlers must run in a specific order.
- The set or order of handlers changes at run time.

## How to use it?

1. Declare a handler interface. Pass the request as one object.
2. Optionally, make a base handler that stores the next handler and forwards by default.
3. Make concrete handlers. Each decides to process and to forward.
4. Let the client or a factory build the chain.
5. Handle short chains and requests that no handler processes.

## Pseudocode

```text
class Handler:
    private field next: Handler

    method setNext(handler):
        next = handler
        return handler

    method handle(request):
        if next != null: return next.handle(request)
        return "unhandled"

class AuthHandler extends Handler:
    method handle(request):
        if not request.user: return "denied"
        return super.handle(request)

// client
chain = new AuthHandler()
chain.setNext(new ValidationHandler()).setNext(new OrderHandler())
chain.handle(request)
```

## Pros and cons

- Pro: You control the order of request handling.
- Pro: Callers are decoupled from the classes that do the work.
- Pro: New handlers do not break client code.
- Con: Some requests can stay unhandled.

## Relations with other patterns

- [Command](behavioral-command.md): Command connects a sender to a receiver in one direction. Handlers can be commands, or the request can be a command.
- [Mediator](behavioral-mediator.md): It removes direct links; senders and receivers talk through one object.
- [Observer](behavioral-observer.md): Receivers subscribe and unsubscribe at run time.
- [Composite](structural-composite.md): A leaf can pass a request up to the root.
- [Decorator](structural-decorator.md): Similar structure. Only a handler can stop the request.

## References

- https://refactoring.guru/design-patterns/chain-of-responsibility
- https://refactoring.guru/design-patterns/chain-of-responsibility/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
