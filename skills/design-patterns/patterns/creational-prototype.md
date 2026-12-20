---
title: Prototype
category: creational
impact: MEDIUM
popularity: 2
complexity: 1
tags: creation, clone, copy, preset
---

# Prototype

Copy existing objects without a dependency on their classes.

## What problems does it solve?

- A copy from outside cannot read private fields.
- A copy from outside must know the concrete class.
- Sometimes the code knows only the interface of the object.

## When to use it?

- The code must copy objects whose concrete classes it does not know, for example third-party objects.
- Many subclasses exist only to hold different setup values.

## How to use it?

1. Declare a `clone` method in an interface or in the existing hierarchy.
2. Copy all fields in `clone`, or in a constructor that accepts an object of the same class.
3. Call the parent copy logic in each subclass.
4. Override `clone` in every subclass, so that it creates its own class.
5. Optionally, keep common prototypes in a registry. The registry returns clones.

## Pseudocode

```text
interface Prototype:
    method clone(): Prototype

class Dialog implements Prototype:
    private field color, modal

    constructor Dialog(source: Dialog):
        this.color = source.color
        this.modal = source.modal

    method clone(): return new Dialog(this)

class Registry:
    field items: map of string to Prototype
    method create(key): return items[key].clone()
```

## Pros and cons

- Pro: You clone objects without coupling to their classes.
- Pro: Clones of preset objects replace repeated setup code.
- Pro: Presets replace subclasses that differ only in setup.
- Con: Objects with circular references are difficult to clone.

## Relations with other patterns

- [Factory Method](creational-factory-method.md): It uses inheritance but needs no setup of a clone. Prototype is the opposite.
- [Abstract Factory](creational-abstract-factory.md): A factory can use prototypes for its creation methods.
- [Command](behavioral-command.md): Clone commands before you save them in a history.
- [Composite](structural-composite.md): Clone complex trees instead of a new construction.
- [Decorator](structural-decorator.md): Clone decorated structures in the same way.
- [Memento](behavioral-memento.md): Prototype is a simpler alternative if the state is small and has no external links.
- [Singleton](creational-singleton.md): A prototype registry can be a singleton.

## References

- https://refactoring.guru/design-patterns/prototype
- https://refactoring.guru/design-patterns/prototype/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
