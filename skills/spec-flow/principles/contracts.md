# Contracts

A contract is an interface whose callers you cannot change in the same commit: a route, an event, a public library or an outside API.

## Rules

- **All that shows is a promise**: callers depend on each behavior that they can see. This includes the order of a list, the text of an error and an empty result. Show only what you want to keep.
- **Add, do not change**: a new field or parameter is optional. Do not remove a field, change its type or give it a new meaning.
- **One version**: extend the present contract. A second version doubles the work, so it needs a reason that the callers have.
- **One error form**: use the error form that the repository has. Do not mix exceptions, null and error objects in one contract.
- **Check the form at the edge**: check the type and the form of outside input one time, where it enters. Inner code trusts it.
- **Keep domain rules inside**: a rule about state, such as "the loan is not returned", stays in the module that owns the state.
- **Outside answers are input**: check the answer of an outside service before the code uses it.
- **Input is not output**: the input type has only what the caller gives. Values that the system makes, such as an ID, are only in the output type.
- **No private details**: an error or an answer does not show stack traces, table names or vendor types.

## Gaps

The request often does not answer these questions. The answer is a decision, not a default.

- Can the list grow without a limit? Then who limits it?
- Which present callers break, and how do they move?
- What does the caller see when the outside service is slow or down?
