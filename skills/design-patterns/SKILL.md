---
name: design-patterns
description: Select a design pattern from the 22 GoF patterns for a design problem, or check a pattern in code. Use when you design or restructure classes, object models or module boundaries: type or state conditionals, subclass explosion, tight coupling, object creation or copying, trees of objects, third-party interfaces, or behavior added to classes that must not change. Use also when the user names a pattern or asks whether to apply one.
---

# Design Patterns

Selection guide for the 22 patterns of the Gang of Four catalog, summarized from refactoring.guru. Each pattern has an impact level from CRITICAL to LOW. The impact sets the order in which you read the candidates. It is not a reason to add a pattern.

## When to Apply

Use these patterns when you:

- Design classes, interfaces or module boundaries.
- Refactor code that shows a signal of the Problem Signals table.
- Review code that uses or names a pattern.
- Compare two patterns, or answer a question about one pattern.

## Select a Pattern

1. Write the problem signal in one sentence. Take it from the code or the design, not from a pattern name.
2. Find the rows of that signal in Problem Signals. If no row fits, compare the signal with the intents in Quick Reference.
3. Read the candidate files in impact order. Quick Reference is only an index: the "When to use it?" conditions and the cons are in the files.
4. Check each candidate against its "When to use it?" section and its cons. Compare it with the design without a pattern.
5. Select the simplest design that solves the problem. End the answer with the decision record.

The selection is complete when each candidate has a check result, and the decision record quotes a condition from the file of the selected pattern. "No pattern" is a valid result: a pattern adds classes, so it must remove a larger cost.

### Decision record

```
**Signal:** <the problem signal, in one sentence>
**Pattern:** <the id of the selected pattern, for example `behavioral-strategy`, or `no pattern`>
**Condition:** <the line of "When to use it?" in the file of the selected pattern that the facts meet, quoted word for word>
**Rejected:** <each other candidate id, with one reason>
**Reason:** <the facts of the problem that meet the condition, and the cost that the pattern adds>
```

For `no pattern`, quote the condition of the nearest candidate that the facts do not meet.

Put the main pattern first on the Pattern line. A supporting pattern can follow it, for example `structural-adapter`, with `creational-factory-method` to create the adapter.

When the user names a pattern, start at step 3 with that pattern and the patterns in its "Relations with other patterns" section.

## Impact Levels

| Priority | Impact | Rule | Count |
|----------|--------|------|-------|
| 1 | CRITICAL | popularity 3, complexity 1 | 4 |
| 2 | HIGH | popularity 3, complexity 2 | 4 |
| 3 | MEDIUM | popularity 2 | 9 |
| 4 | LOW | popularity 1 | 5 |

Popularity and complexity are the 0 to 3 star ratings of refactoring.guru. Each pattern file has them in its frontmatter.

## Problem Signals

The candidates of a row are in order of fit. The impact of a row is the impact of its first candidate.

| Impact | Signal | Candidates |
|--------|--------|------------|
| CRITICAL | Code depends on the concrete class that it creates | factory-method, abstract-factory, prototype |
| CRITICAL | A caller needs an interface that a class does not have | adapter, facade |
| CRITICAL | Operations must be queued, logged or undone | command, memento |
| CRITICAL | A conditional selects a variant of one algorithm | strategy, state |
| HIGH | Families of objects must match each other | abstract-factory |
| HIGH | A constructor has many optional parameters | builder |
| HIGH | Callers walk a complex collection | iterator, visitor |
| HIGH | An unknown set of objects must react to a change | observer, mediator |
| MEDIUM | Code copies objects of unknown classes | prototype |
| MEDIUM | All code must share exactly one instance | singleton |
| MEDIUM | Objects form a tree of parts and wholes | composite |
| MEDIUM | There is a subclass for each combination of features | decorator, bridge |
| MEDIUM | Callers use a complex subsystem in many steps | facade, adapter |
| MEDIUM | A request passes a sequence of checks | chain-of-responsibility |
| MEDIUM | Many components call each other | mediator, observer |
| MEDIUM | The same state conditionals occur in many methods | state, strategy |
| MEDIUM | Classes repeat one algorithm with small differences | template-method, strategy |
| LOW | Abstraction and platform change independently | bridge |
| LOW | Too many similar objects use too much RAM | flyweight |
| LOW | A heavy object needs lazy loading, access checks or a cache | proxy |
| LOW | Earlier state must return without exposing private fields | memento, command |
| LOW | New operations must work on a stable class hierarchy | visitor |

## Quick Reference

### 1. CRITICAL

- `creational-factory-method` - Subclasses select the class of the object that a superclass creates
- `structural-adapter` - Convert an interface so that incompatible objects work together
- `behavioral-command` - Turn a request into an object that you can queue, log or undo
- `behavioral-strategy` - Put each algorithm variant in its own class, and swap them at run time

### 2. HIGH

- `creational-abstract-factory` - Create families of matching objects without their concrete classes
- `creational-builder` - Construct a complex object step by step
- `behavioral-iterator` - Walk a collection without knowledge of its structure
- `behavioral-observer` - Notify subscribers about events in a publisher

### 3. MEDIUM

- `creational-prototype` - Copy objects without a dependency on their classes
- `creational-singleton` - Give a class one instance and one global access point
- `structural-composite` - Use a tree of objects as one object
- `structural-decorator` - Add behavior at run time with wrapper objects
- `structural-facade` - Give a simple interface to a complex subsystem
- `behavioral-chain-of-responsibility` - Pass a request along a chain of handlers
- `behavioral-mediator` - Components talk only through a mediator object
- `behavioral-state` - Change behavior when the internal state changes
- `behavioral-template-method` - A superclass fixes the algorithm outline, and subclasses override steps

### 4. LOW

- `structural-bridge` - Split a class into abstraction and implementation hierarchies
- `structural-flyweight` - Share common state between many objects to save RAM
- `structural-proxy` - Put a substitute in front of an object to control access
- `behavioral-memento` - Save and restore state without access to private fields
- `behavioral-visitor` - Move operations out of the classes that they work on

## How to Use

Read a pattern file for the full detail:

```
patterns/behavioral-strategy.md
patterns/structural-decorator.md
```

Each pattern file contains:

- Frontmatter: title, category, impact, popularity, complexity and tags
- The problems that the pattern solves
- When to use it
- How to use it, in numbered steps
- Pseudocode
- Pros and cons
- Relations with other patterns, with links to their files
- References to the source pages
