# By type

## When to use

- The app has fewer than about ten screens and one developer or two.

## Flow

```text
page -> hook (steps) -> api -> HTTP API (rules again)
          |     |
          |     +-> utils (rules)
          v
      query cache
```

## Folder hierarchy

```text
src/
├── pages/       # one file for each route
├── components/  # the parts of the pages
├── hooks/       # the steps, the cache
├── api/         # one request in each file
├── types/       # the types, the errors
├── utils/       # the rules, as pure functions
├── lib/         # the HTTP client, the cache settings
├── config/      # the settings
├── router.tsx   # the routes
└── main.tsx     # starts the app, the providers
tests/
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `pages/` | The screens | `components/`, `hooks/`, `types/`, `utils/` |
| `components/` | Parts with no HTTP call | `utils/` |
| `hooks/` | The state and the calls | `api/`, `utils/`, `types/` |
| `api/` | One request in each file | `lib/`, `types/` |
| `utils/` | The rules | `types/` |
| `lib/` | The HTTP client, the cache settings | `config/` |

## Good and Bad

- **Good:** There are few folders, and each file has an obvious place.
- **Bad:** One change touches each folder, and this grows with the app.

## Code

The code is the same as in `feature-folders.md`. Only the folders are different.
