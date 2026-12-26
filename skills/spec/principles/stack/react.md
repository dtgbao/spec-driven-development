# Stack: React in the browser

Checked: 2026-12-25

| Need | Options, most used first |
|---|---|
| Build | **Vite** · Next.js (a server must render the pages) · TanStack Start |
| Routes | **React Router** · TanStack Router (typed routes and search values) |
| Data of a server | **TanStack Query** · SWR (reads with few changes) |
| Components and design system | **shadcn/ui** with Tailwind · MUI (a finished look) · Ant Design (dense admin pages) |
| A component that the library does not have | **Radix** · Base UI · UI SDK (beta) |
| State of the whole app that no server owns | None, until one appears. Then **Zustand** · Redux Toolkit (a large team) · Jotai (many small values) |
| Forms | **React Hook Form** · TanStack Form · Formik |
| Check of an input | **Zod** · Valibot (a small bundle) · Yup |
| Common hooks | **usehooks-ts** · react-use · ahooks |
| Tests | **Vitest** with Testing Library · Jest |
| Tests of the full app | **Playwright** · Cypress |
| Lint | ESLint (a plugin that Oxlint does not have) · **Oxlint** · Biome |
| Format | Prettier · **Oxfmt** · Biome |
| Types | **TypeScript** with `strict` |

## Layouts

- **By feature**: `src/app/` with the routes and providers, `src/features/<feature>/`, `src/components/` for shared parts, `src/lib/`, `tests/`
- By type (fewer than about ten screens): `src/pages/`, `src/components/`, `src/hooks/`, `src/api/`, `tests/`
