# Template Method

**Category:** Behavioral

A superclass defines the outline of an algorithm. Subclasses override some steps.

## What problems does it solve?

- Several classes have almost the same algorithm, for example parsers for DOC, CSV and PDF.
- The shared code is duplicated.
- Clients use conditionals to select the class.

## When to use it?

- Clients can extend some steps, but not the structure.
- Several classes differ only in small parts of an algorithm.

## How to use it?

1. Divide the algorithm into steps.
2. Make an abstract base class with the template method.
3. Declare the steps as abstract or default methods.
4. Add hooks, which are empty optional steps, around key steps.
5. Make one subclass for each variation.
6. Do not let subclasses override the template method.

## Pseudocode

```text
class DataMiner:
    method mine(path):                 // template method, final
        file = openFile(path)
        raw  = extract(file)
        data = parse(raw)
        afterParse(data)
        report(analyze(data))

    abstract method openFile(path)
    abstract method extract(file)
    abstract method parse(raw)
    method afterParse(data):           // hook, empty
    method analyze(data): // default
    method report(result): // default

class CsvMiner extends DataMiner:
    // implements openFile, extract, parse
```

## Relations with other patterns

- [Factory Method](factory-method.md): A special case of Template Method. It can also be one step of it.
- [Strategy](strategy.md): Strategy uses composition and changes at run time. Template Method uses inheritance and is static.

## References

- https://refactoring.guru/design-patterns/template-method
- https://refactoring.guru/design-patterns/catalog
