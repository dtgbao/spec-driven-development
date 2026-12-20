---
title: Memento
category: behavioral
impact: LOW
popularity: 1
complexity: 3
tags: snapshot, undo, rollback, encapsulation
---

# Memento

Save and restore the state of an object without access to its details.

## What problems does it solve?

- Undo needs snapshots of the object state.
- Other objects cannot read private fields.
- Public fields break encapsulation and couple classes to each change.

## When to use it?

- You need snapshots to restore state, for example undo or a transaction rollback.
- Direct access to fields would break encapsulation.

## How to use it?

1. Select the **originator**, the owner of the state.
2. Make an immutable **memento** class for that state.
3. Hide its content from all other classes, with a nested class or a narrow interface.
4. The originator creates mementos and restores itself from them.
5. A **caretaker** stores the mementos and decides when to restore.
6. Limit the history, because snapshots use RAM.

## Pseudocode

```text
class Editor:                          // originator
    private field text, cursor

    method save():
        return new Snapshot(text, cursor)

    method restore(snapshot):
        text = snapshot.text
        cursor = snapshot.cursor

    class Snapshot:                    // nested, immutable
        private field text, cursor

class History:                         // caretaker
    field stack

    method backup(): stack.push(editor.save())
    method undo():
        if stack is not empty:
            editor.restore(stack.pop())
```

## Pros and cons

- Pro: You make snapshots without breaking encapsulation.
- Pro: The caretaker keeps the history, so the originator stays simple.
- Con: Frequent snapshots use a lot of RAM.
- Con: Caretakers must delete old mementos.
- Con: Dynamic languages cannot guarantee that a memento stays unchanged.

## Relations with other patterns

- [Command](behavioral-command.md): Commands run operations. Mementos save the state before each one.
- [Iterator](behavioral-iterator.md): A memento saves the iteration state.
- [Prototype](creational-prototype.md): A simpler alternative if the state is small and has no external links.

## References

- https://refactoring.guru/design-patterns/memento
- https://refactoring.guru/design-patterns/memento/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
