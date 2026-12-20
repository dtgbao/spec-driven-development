---
title: Composite
category: structural
impact: MEDIUM
popularity: 2
complexity: 2
tags: tree, recursion, part-whole
---

# Composite

Compose objects into trees. Use a single object and a group in the same way.

## What problems does it solve?

- The model is a tree, for example boxes that hold products and other boxes.
- A total price needs knowledge of each class and each nesting level.

## When to use it?

- You have a tree structure of objects.
- Client code must treat simple and complex elements the same way.

## How to use it?

1. Confirm that the model is a tree of leaves and containers.
2. Declare a component interface with methods that fit both.
3. Make the leaf classes.
4. Make the container class. It stores children of the component type.
5. The container delegates to its children and combines the results.
6. Add methods to add and remove children. In the interface, they break Interface Segregation.

## Pseudocode

```text
interface Item:
    method price(): number

class Product implements Item:
    field value
    method price(): return value

class Box implements Item:
    field children: list of Item

    method add(item):    children.add(item)
    method remove(item): children.remove(item)

    method price():
        total = 0
        foreach child in children:
            total += child.price()
        return total
```

## Pros and cons

- Pro: Polymorphism and recursion make trees easy to use.
- Pro: New element types do not break the code that uses the tree.
- Con: Very different classes need an over-general common interface.

## Relations with other patterns

- [Builder](creational-builder.md): Recursive steps can build the tree.
- [Chain of Responsibility](behavioral-chain-of-responsibility.md): A leaf can pass a request up through its parents.
- [Iterator](behavioral-iterator.md): It walks the tree.
- [Visitor](behavioral-visitor.md): It runs an operation on the whole tree.
- [Flyweight](structural-flyweight.md): Shared leaf nodes save RAM.
- [Decorator](structural-decorator.md): A decorator has one child and adds behavior. A composite combines many children. You can use both.
- [Prototype](creational-prototype.md): Clone complex trees instead of a new construction.

## References

- https://refactoring.guru/design-patterns/composite
- https://refactoring.guru/design-patterns/composite/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
