# Backend

A server checks a request, applies the rules of the domain and saves the result. Keep these three apart, so that each one can change alone.

```text
POST /orders                          # route: OrderIn -> 201 OrderOut
  OrderService.place(member, items)   # the rules, and one transaction
    OrderRepository.add(order)        # the queries
    jobs.send_receipt(order.id)       # after the commit
```

## Rules

- **What the app has comes first**: keep its layers. The layers below are for a new app, or for an app that has them. Do not add a layer that only passes calls.
- **Calls go one way**: route, then service, then repository. No layer calls back.
- **A thin route**: it reads the input, calls one method of a service, and turns the result or the error into a status.
- **The service knows no framework**: it takes plain values and raises errors of the domain. So a job, a command and a test can call it.
- **The domain owns the rules of its state**: one type or module refuses an illegal change. The service asks it, and does not repeat the rule.
- **The repository has all queries**: one for each thing that is saved as a whole, not one for each table. It does not commit.
- **One transaction for each use case**: the service commits one time. The session of the data library is the unit of work. Write a class for it only when one use case saves through two or more repositories. Do no slow outside call in the transaction.
- **Dependencies come from outside**: a service gets its repository, client and clock as arguments. One place builds them, so a test can give others.
- **Three shapes of data**: the input, the output and the stored row have separate types. The output type reads the row, so no route returns a stored row.
- **The database guards the rules too**: unique, foreign key, check and not null. A check only in code loses a race.
- **Each change of a table is a migration**: add first, fill, then remove in a later release. The old code runs during the release.
- **Load what you need in the query**: a lazy load makes one query for each row, and it fails in async code. Each list query has an index and a limit.
- **One session for each request or job**: two tasks at the same time never share it.
- **Slow work leaves the request**: save a row with a status, commit, give the job only the ID, and answer.
- **Nothing blocks the event loop**: an async handler has only async I/O. CPU work goes to another process.

## Gaps

- What does the caller see while a job waits, runs or fails?
- Who can read and change each stored item?
