---
title: Iterator
category: behavioral
impact: HIGH
popularity: 3
complexity: 2
tags: traversal, collection, cursor
---

# Iterator

Walk through a collection without knowledge of its internal structure.

## What problems does it solve?

- Lists, stacks, trees and graphs need different walk code.
- One collection can need several walk algorithms.
- These algorithms hide the main job of the collection: data storage.
- Client code becomes coupled to concrete collection classes.

## When to use it?

- You want to hide a complex data structure.
- You want to remove duplicate walk code.
- The code must walk different or unknown structures.

## How to use it?

1. Declare the iterator interface, at least a "next element" method.
2. Declare the collection method that returns an iterator.
3. Make concrete iterators. Each holds one collection and its own position.
4. Implement the method in each collection.
5. Replace walk code in clients with iterators.

Many languages have this built in. Use it, for example `__iter__` or `yield`.

## Pseudocode

```text
interface Iterator:
    method hasNext(): bool
    method next(): element

interface Collection:
    method createIterator(): Iterator

class DepthFirstIterator implements Iterator:
    field stack

    constructor DepthFirstIterator(tree): stack = [tree.root]
    method hasNext(): return stack is not empty
    method next():
        node = stack.pop()
        stack.pushAll(reverse(node.children))
        return node

// client
it = tree.createIterator()
while it.hasNext(): process(it.next())
```

## Pros and cons

- Pro: Traversal code is separate from collections and clients.
- Pro: New collections and iterators do not break code.
- Pro: Several iterators can walk one collection at the same time.
- Pro: You can pause an iteration and continue later.
- Con: It is too much for simple collections.
- Con: It can be slower than direct access to special collections.

## Relations with other patterns

- [Composite](structural-composite.md): Iterators walk Composite trees.
- [Factory Method](creational-factory-method.md): Collection subclasses can return matching iterators.
- [Memento](behavioral-memento.md): It saves the iteration position for a rollback.
- [Visitor](behavioral-visitor.md): The iterator walks, and the visitor operates on each element.

## References

- https://refactoring.guru/design-patterns/iterator
- https://refactoring.guru/design-patterns/iterator/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
