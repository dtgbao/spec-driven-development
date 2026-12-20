---
title: Adapter
category: structural
impact: CRITICAL
popularity: 3
complexity: 1
tags: interface, conversion, legacy, third-party
---

# Adapter

Let objects with incompatible interfaces work together.

## What problems does it solve?

- A useful class has an interface that your code cannot use.
- Example: your data is XML, but a library accepts only JSON.
- You cannot or must not change the library.

## When to use it?

- You want to use an existing, legacy or third-party class with an incompatible interface.
- Several subclasses lack a function that you cannot add to the superclass.

## How to use it?

1. Find the service class that you cannot change, and the clients that need it.
2. Declare the interface that the clients expect.
3. Create the adapter. Implement that interface.
4. Store a reference to the service, usually from the constructor.
5. Convert the data in each method, then delegate to the service.
6. Let clients use only the client interface.

## Pseudocode

```text
interface Analytics:
    method analyze(data: XML)

class JsonLibrary:                 // cannot change
    method analyzeJson(data: JSON)

class AnalyticsAdapter implements Analytics:
    private field service: JsonLibrary

    constructor AnalyticsAdapter(service):
        this.service = service

    method analyze(data: XML):
        json = convertXmlToJson(data)
        service.analyzeJson(json)
```

## Pros and cons

- Pro: Conversion code is separate from business logic.
- Pro: New adapters do not break client code.
- Con: New interfaces and classes add complexity. A change to the service class can be simpler.

## Relations with other patterns

- [Bridge](structural-bridge.md): You design Bridge at the start. You add Adapter to an existing application.
- [Decorator](structural-decorator.md): It keeps or extends the interface and allows recursion. Adapter changes the interface.
- [Proxy](structural-proxy.md): It keeps the same interface.
- [Facade](structural-facade.md): It defines a new interface for a whole subsystem. Adapter usually wraps one object.
- [State](behavioral-state.md): Similar structure with composition, but a different problem.
- [Strategy](behavioral-strategy.md): Similar structure with composition, but a different problem.

## References

- https://refactoring.guru/design-patterns/adapter
- https://refactoring.guru/design-patterns/adapter/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
