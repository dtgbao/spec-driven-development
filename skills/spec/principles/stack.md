# Stack

A stack is the set of libraries and services that a change builds on. A popular library has more tests, docs and readers than your own code.

## Rules

- **What the repository has comes first**: use its library for the need. A second library for the same need must have a reason that the user accepts.
- **Do not build what a library gives**: a cache, a retry, a form, a dialog, a queue and a migration tool exist. Write your own only when each library fails a fact of the project. Name that fact.
- **A need comes first**: each choice answers a need of this change. A popular tool with no need is only cost.
- **The smallest set that is sufficient**: compare the team, the load and the budget. A job table in the present database is sufficient for low load. A broker is better for many jobs, many workers or a priority.
- **The parts fit each other**: a component library brings its design system, its theme and its form controls. A framework brings its validation and its dependency injection.
- **One real alternative**: name it, and say which fact decides. "Popular" alone is not a fact.
- **Current facts**: look in the package registry for the version, the last release and a beta status. Your memory is old.

## Needs

These are the usual first candidates. For another language or framework, use the library that its community uses for the same need.

| Need of a backend | Python | TypeScript |
|---|---|---|
| Routes and validation | FastAPI with Pydantic | NestJS, Fastify or Hono, with Zod |
| Database access | SQLAlchemy with an async session | Drizzle, Prisma |
| Migrations | Alembic | The tool of Drizzle or Prisma |
| Jobs outside the request | Celery, Dramatiq | BullMQ |
| Message broker | RabbitMQ, Redis, Amazon SQS | RabbitMQ, Redis, Amazon SQS |
| Retry with a delay | Tenacity, or the retry of the job library | p-retry, or the retry of the job library |

| Need of a web frontend | React | Vue |
|---|---|---|
| Data of a server | TanStack Query, SWR | TanStack Query |
| Components and design system | shadcn/ui, HeroUI, Material UI | shadcn-vue, Vuetify |
| Behavior of an own component | UI SDK (beta), Radix | UI SDK (beta), Reka UI |
| State that far views share | Zustand, Jotai, Redux Toolkit | Pinia |
| Forms | React Hook Form with Zod | VeeValidate with Zod |
| Small utilities | usehooks, react-use | VueUse |
