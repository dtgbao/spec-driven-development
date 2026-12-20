---
title: Facade
category: structural
impact: MEDIUM
popularity: 2
complexity: 1
tags: subsystem, simple interface, layer
---

# Facade

Give a simple interface to a library, a framework, or a set of classes.

## What problems does it solve?

- Client code must create many subsystem objects and call them in the correct order.
- Business logic then depends on third-party details.

## When to use it?

- You need a small, clear interface to a complex subsystem.
- You want to divide a subsystem into layers with one entry point each.

## How to use it?

1. Check that a simpler interface is possible and hides many classes.
2. Implement it in a facade class that redirects calls to the subsystem.
3. Let the facade initialize the subsystem, if the client does not.
4. Make all clients use only the facade.
5. Split the facade if it becomes too large.

## Pseudocode

```text
class VideoConverter:                  // facade
    method convert(filename, format): File
        source = new VideoFile(filename)
        codec  = CodecFactory.extract(source)
        buffer = BitrateReader.read(source, codec)
        result = BitrateReader.convert(buffer, codecFor(format))
        return new AudioMixer().fix(result)

// client
mp4 = new VideoConverter().convert("cats.ogg", "mp4")
```

## Pros and cons

- Pro: Your code is isolated from a complex subsystem.
- Con: A facade can become a god object coupled to all classes.

## Relations with other patterns

- [Adapter](structural-adapter.md): Adapter makes an existing interface usable. Facade defines a new one for many objects.
- [Abstract Factory](creational-abstract-factory.md): An alternative if you only hide object creation.
- [Flyweight](structural-flyweight.md): Flyweight makes many small objects. Facade is one object for a subsystem.
- [Mediator](behavioral-mediator.md): Both organize coupled classes. Subsystem objects do not know a facade; components talk only through a mediator.
- [Singleton](creational-singleton.md): A facade is often a singleton.
- [Proxy](structural-proxy.md): Both buffer a complex entity. Only a proxy has the same interface as its service.

## References

- https://refactoring.guru/design-patterns/facade
- https://refactoring.guru/design-patterns/facade/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
