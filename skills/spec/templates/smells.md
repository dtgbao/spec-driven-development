# Smell baseline

The Standards axis uses these smells from Fowler, *Refactoring*, chapter 3, also in a repository with no documented standard.

- A documented rule of the repository always wins. If a rule permits a form that a smell names, do not report the smell.
- Each smell is a judgement call. Write "possible <smell>". Its severity is P3 or P4, never higher.
- Skip a form that a tool already enforces, for example a linter rule.

Each line gives the smell, then the fix.

- **Mysterious Name**: a name does not tell what the function, variable or type does or holds. Fix: rename it. If no clear name comes, the design is not clear.
- **Duplicated Code**: the same logic is in more than one hunk or file of the change. Fix: move it into one function, and call that function from each place.
- **Feature Envy**: a function uses the data of another object more than its own data. Fix: move the function to that data.
- **Data Clumps**: the same fields or parameters always go together. Fix: put them into one type, and pass that type.
- **Primitive Obsession**: a string or a number stands for a domain concept. Fix: give the concept its own small type.
- **Repeated Switches**: the same `switch` or `if` chain on the same type is in more than one place. Fix: use polymorphism, or one map for all places.
- **Shotgun Surgery**: one logical change needs edits in many files. Fix: put the parts that change together into one module.
- **Divergent Change**: one module changes for different reasons. Fix: split it, so that each module changes for one reason.
- **Speculative Generality**: an abstraction, a parameter or a hook that the spec does not need. Fix: remove it, and write the direct form.
- **Message Chains**: a caller goes through a long chain, for example `a.b().c().d()`. Fix: put the chain behind one function of the first object.
- **Middle Man**: a class or function only sends each call to another one. Fix: remove it, and call the target directly.
- **Refused Bequest**: a subclass ignores or overrides most of what it gets from its parent. Fix: use composition, not inheritance.
