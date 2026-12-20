---
title: Observer
category: behavioral
impact: HIGH
popularity: 3
complexity: 2
tags: event, subscription, publish-subscribe, notification
---

# Observer

Subscribers get a notification about events in a publisher.

## What problems does it solve?

- Clients check again and again for a change, which wastes time.
- A broadcast to all clients wastes resources and annoys some of them.

## When to use it?

- A change in one object must change other objects, and the set is unknown or dynamic.
- Some objects must observe others only for a limited time.

## How to use it?

1. Split the logic into a publisher and subscribers.
2. Declare a subscriber interface with an `update` method.
3. Declare methods to subscribe and unsubscribe.
4. Keep the subscriber list in a base class or a helper object.
5. Notify all subscribers after each important event.
6. The client creates and registers the subscribers.

Do not depend on the order of notifications.

## Pseudocode

```text
interface Subscriber:
    method update(event)

class Publisher:
    private field subscribers: list

    method subscribe(s):   subscribers.add(s)
    method unsubscribe(s): subscribers.remove(s)
    method notify(event):
        foreach s in subscribers:
            s.update(event)

class Store extends Publisher:
    method addProduct(product):
        notify(product)

class Customer implements Subscriber:
    method update(product): sendMail(product)
```

## Pros and cons

- Pro: New subscribers need no change to the publisher.
- Pro: You connect objects at run time.
- Con: Subscribers receive notifications in a random order.

## Relations with other patterns

- [Chain of Responsibility](behavioral-chain-of-responsibility.md): It passes a request along a chain.
- [Command](behavioral-command.md): It connects senders to receivers in one direction.
- [Mediator](behavioral-mediator.md): It removes mutual dependencies through one object. It can use Observer for its events.

## References

- https://refactoring.guru/design-patterns/observer
- https://refactoring.guru/design-patterns/observer/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
