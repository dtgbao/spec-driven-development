---
title: Singleton
category: creational
impact: MEDIUM
popularity: 2
complexity: 1
tags: single instance, global access, shared resource
---

# Singleton

Give a class only one instance and one global access point.

## What problems does it solve?

The pattern solves two problems, so it breaks the Single Responsibility Principle.

- A shared resource, for example a database, needs exactly one instance.
- Code needs global access, but other code must not overwrite the instance.

## When to use it?

- All clients must share one instance of a class.
- You need more control than a global variable gives.

## How to use it?

1. Add a private static field for the instance.
2. Add a public static method that returns it.
3. Create the instance on the first call (lazy initialization).
4. Make the constructor private.
5. Replace constructor calls with calls to the static method.

Note: protect the first call with a lock if several threads use it.

## Pseudocode

```text
class Database:
    private static field instance
    private static field lock

    private constructor Database():
        // open the connection

    static method getInstance():
        if instance == null:
            acquire(lock):
                if instance == null:
                    instance = new Database()
        return instance

// client
Database.getInstance().query("SELECT ...")
```

## Pros and cons

- Pro: The class has only one instance.
- Pro: All code has one access point to it.
- Pro: The instance is created only on first use.
- Con: It solves two problems, so it breaks the Single Responsibility Principle.
- Con: It can hide components that know too much about each other.
- Con: Threads need special protection.
- Con: Client code is difficult to unit test, because the instance is difficult to mock.

## Relations with other patterns

- [Facade](structural-facade.md): One facade object is usually enough, so a facade can be a singleton.
- [Flyweight](structural-flyweight.md): Flyweight can have many instances with different state, and they do not change. A singleton is one instance that can change.
- [Abstract Factory](creational-abstract-factory.md): It can be a singleton.
- [Builder](creational-builder.md): It can be a singleton.
- [Prototype](creational-prototype.md): It can be a singleton.

## References

- https://refactoring.guru/design-patterns/singleton
- https://refactoring.guru/design-patterns/singleton/java/example (popularity and complexity)
- https://refactoring.guru/design-patterns/catalog
