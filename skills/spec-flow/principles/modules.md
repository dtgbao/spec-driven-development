# Modules and interfaces

A deep module does much behind a small interface. Callers learn little, and a change stays in one place.

## Terms

- **Interface**: all that a caller must know: the signature, the order of calls, the limits, the errors and the configuration.
- **Seam**: the place where the interface is. You can change the behavior there without an edit of the caller.
- **Adapter**: a concrete thing that satisfies an interface at a seam.

## Rules

- **Small interface**: use the fewest methods and parameters that do the work. Hide each detail that the caller does not need.
- **Deletion test**: imagine that the module is gone. If its complexity goes away too, it only passes calls. Remove it. If the complexity comes back in many callers, keep it.
- **Real seams only**: add an interface for a dependency only when two adapters need it. A production adapter and a test fake are two. One adapter is only indirection.
- **Known variants**: if the repository has all variants, list them in one place in the code. One new line for a new variant is a small cost. Find them at run time only if other people add variants without a change to this code.
- **Dependencies come in**: a module gets its clock, its gateway and its store from the caller. It does not create them.
- **Results go out**: return a result where you can. A hidden side effect is hard to test and easy to miss.
- **Full contract**: if a caller must know an order, a limit or an error, write it next to the signature.
- **One test surface**: tests use the same interface as the callers. If a test must go past the interface, change the shape of the module.

## Dependencies

| Dependency | Form |
|---|---|
| Calculation or state in memory | No seam. Test through the interface |
| Store that can run on localhost | A seam inside the module. Callers do not see it |
| Your own service across a network | An interface that the module owns, with a network adapter and a fake in memory |
| Service of another company | An interface that the module owns. Only its adapter knows the vendor types |

## Compare two shapes

- **Depth**: which shape gives callers more for each fact that they must learn?
- **Locality**: in which shape does the next change touch fewer files?
- To get a different second shape, change the goal: the fewest methods, or the simplest call for the most common caller.
