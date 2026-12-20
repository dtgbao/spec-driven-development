---
title: Command
category: behavioral
impact: CRITICAL
popularity: 3
complexity: 1
tags: request object, undo, queue, history
---

# Command

Turn a request into an object that holds all data of the request.

## What problems does it solve?

- Each button needs a subclass for its own action.
- The GUI depends on changeable business logic.
- Button, menu and shortcut duplicate the same operation.

## When to use it?

- You want to give operations to objects as parameters.
- You want to queue, schedule, log or send operations.
- You want undo and redo.

## How to use it?

1. Declare a command interface with one execute method.
2. Make concrete commands. The constructor stores the receiver and the arguments.
3. Give senders a command field. Senders use only the interface.
4. Senders run the command and do not call the receiver.
5. Create receivers, then commands, then senders.
6. For undo, keep a history. Save state before each run, or run the inverse operation.

## Pseudocode

```text
interface Command:
    method execute()
    method undo()

class PasteCommand implements Command:
    field editor, backup

    method execute():
        backup = editor.text
        editor.paste()

    method undo(): editor.text = backup

class Button:                          // sender
    field command: Command
    method click():
        command.execute()
        history.push(command)

// undo
history.pop().undo()
```

## Pros and cons

- Pro: Callers are decoupled from the classes that do the work.
- Pro: New commands do not break client code.
- Pro: You get undo and redo.
- Pro: You get deferred execution.
- Pro: Simple commands combine into a complex one.
- Con: A new layer between senders and receivers adds complexity.

## Relations with other patterns

- [Chain of Responsibility](behavioral-chain-of-responsibility.md): Handlers can be commands, or the request can be a command.
- [Mediator](behavioral-mediator.md): It removes direct links between senders and receivers.
- [Observer](behavioral-observer.md): Receivers subscribe to requests at run time.
- [Memento](behavioral-memento.md): It saves the state for undo before each command.
- [Strategy](behavioral-strategy.md): Command makes any operation an object. Strategy swaps ways to do one thing.
- [Prototype](creational-prototype.md): Clone commands before you save them.
- [Visitor](behavioral-visitor.md): A more powerful command for objects of different classes.

## References

- https://refactoring.guru/design-patterns/command
- https://refactoring.guru/design-patterns/command/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
