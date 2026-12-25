# Backend

A backend checks a request, applies a rule and saves the result. The rule must stay clear when the framework, the database or the queue changes.

## Rules

- **Follow the present structure**: the layers below are for a new app, or for a module that already has them. Do not add a layer that only passes calls.
- **Each layer has one task**: the route translates HTTP. The service does one use case. The domain owns the rules of its state. The repository reads and writes.
- **The framework stays at the edge**: a service and a domain type import no web framework, no ORM session and no vendor client. So a job, a command and a test call the same service.
- **Each boundary has its type**: the request, the answer and the table row are separate types, for example two Pydantic models and one SQLAlchemy model. Map them at the edge. A new column then does not change the API.
- **Dependencies are injected**: one place builds the session, the repositories, the clock and the clients. Use the injection of the framework, for example `Depends`. A test replaces them there.
- **A repository for each aggregate**: it returns domain objects, and it hides the query. It never commits.
- **One unit of work for each use case**: the service opens one transaction and commits one time. An error before the commit leaves nothing. Do no slow outside call in the transaction.
- **One async session for each request or job**: two tasks never share it. Load each relation in the query, because a late load fails in async code. A blocking call does not run in the event loop.
- **The database protects the rule**: use a unique, check or foreign key constraint where two requests can break the rule. Each list query has an index and a limit.
- **A schema change is a migration**: expand first, fill the data, then remove the old part in a later release. The old code runs during the release.
- **Long work leaves the request**: save a job, answer with a status and let a worker do it. Do this for work that is slow, uses much CPU or must survive a restart. The job has an ID, not the data.

## Shape

```text
POST /orders                      # route: checks the form, maps the answer
  PlaceOrder.run(command)         # service: no framework type
    uow.orders.get(id)            # repository: hides the query
    order.place(now)              # domain: refuses an illegal change
    uow.outbox.add(OrderPlaced)   # same transaction as the order
    uow.commit()                  # one time
```
