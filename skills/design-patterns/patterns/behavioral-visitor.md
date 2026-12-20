---
title: Visitor
category: behavioral
impact: LOW
popularity: 1
complexity: 3
tags: double dispatch, operation, object structure
---

# Visitor

Separate algorithms from the objects that they operate on.

## What problems does it solve?

- You must add an operation, for example XML export, to many node classes.
- Changes to stable production classes are risky.
- The new behavior does not belong in those classes.

## When to use it?

- You run an operation on all elements of a complex structure.
- You want to move secondary behavior out of the main classes.
- A behavior applies only to some classes of a hierarchy.

## How to use it?

1. Declare a visitor interface with one method for each element class.
2. Add an `accept(visitor)` method to the elements.
3. Each element calls the visitor method for its own class (**double dispatch**).
4. Make one concrete visitor for each behavior.
5. The client creates visitors and passes them to elements.

A new element class forces a change in every visitor.

## Pseudocode

```text
interface Visitor:
    method visitCity(c: City)
    method visitIndustry(i: Industry)

class City:
    method accept(v: Visitor): v.visitCity(this)

class Industry:
    method accept(v: Visitor): v.visitIndustry(this)

class XmlExport implements Visitor:
    method visitCity(c):     write("<city/>")
    method visitIndustry(i): write("<industry/>")

// client
export = new XmlExport()
foreach node in graph: node.accept(export)
```

## Pros and cons

- Pro: New behavior works on many classes without changes to them.
- Pro: Variants of one behavior are in one class.
- Pro: A visitor can collect data while it walks a structure.
- Con: Each new or removed element class changes all visitors.
- Con: Visitors can lack access to private members of elements.

## Relations with other patterns

- [Command](behavioral-command.md): Visitor is a powerful version of Command for objects of different classes.
- [Composite](structural-composite.md): A visitor operates on a whole tree.
- [Iterator](behavioral-iterator.md): The iterator walks the structure, and the visitor operates on each element.

## References

- https://refactoring.guru/design-patterns/visitor
- https://refactoring.guru/design-patterns/visitor/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
