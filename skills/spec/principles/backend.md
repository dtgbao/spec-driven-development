# Backend

A server checks a request, applies the rules of the domain and saves the result. Keep these three apart, so that each one can change alone.

```text
POST /orders                          # route: OrderIn -> 201 OrderOut
  OrderService.place(member, items)   # the rules, and one transaction
    OrderRepository.add(order)        # the queries
    jobs.send_receipt(order.id)       # after the commit
```

## Rules

- **What the app has comes first**: keep its layers. The user selects the layers of a new app, and that choice wins over the names below. Do not add a layer that only passes calls.
- **Calls go one way**: route, then service, then repository. No layer calls back.
- **A thin route**: it reads the input, calls one method of a service, and turns the result into a status.
- **Errors become a status in one place**: a common error, such as not found, has one shared handler. Each module has the handlers of its own errors. No file knows the errors of all modules.
- **The service knows no framework**: it takes plain values and raises errors of the domain. So a job, a command and a test can call it.
- **The domain owns the rules of its state**: one type or module refuses an illegal change. The service asks it, and does not repeat the rule.
- **The repository has all queries**: one for each thing that is saved as a whole, not one for each table. It does not commit.
- **One transaction for each use case**: the service commits one time, as the last step. All its repositories share one session or transaction of the data library, and this is the unit of work. In Hexagonal, the use case commits through a small port, so it does not import the data library. If the library has only transactions with a callback, the port runs the steps in one. Do no slow outside call in the transaction.
- **Request-scoped commit**: the service commits, unless the user selected a commit for each request. Hexagonal never uses it. Then the dependency of the session commits after the route returns, and no other code commits. An ID that you need earlier comes from a flush.
- **No event before the commit**: with a request-scoped commit, a `publish()` in the service runs before the commit. A rollback cannot take it back. Save the event in an outbox table in the same transaction. A worker sends it.
- **Workers and commands open their own transaction**: they have no request, so no dependency commits for them. Each one has its own transaction block.
- **Dependencies come from outside**: a service gets its repository, client and clock as arguments. One place builds them, so a test can give others.
- **Three shapes of data**: the input, the output and the stored row have separate types. The output type reads the row, so no route returns a stored row. The input type refuses an unknown field, and checks only the form. A rule that needs stored data stays in the domain.
- **The database guards the rules too**: unique, foreign key, check and not null. A check only in code loses a race.
- **Each change of a table is a migration**: add first, fill, then remove in a later release. The old code runs during the release.
- **Load what you need in the query**: a lazy load makes one query for each row, and it fails in async code. Each list query has an index and a limit.
- **One session for each request or job**: two tasks at the same time never share it.
- **Slow work leaves the request**: save a row with a status, commit, give the job only the ID, and answer.
- **Nothing blocks the event loop**: an async handler has only async I/O. CPU work goes to another process.

## Gaps

- What does the caller see while a job waits, runs or fails?
- Who can read and change each stored item?
