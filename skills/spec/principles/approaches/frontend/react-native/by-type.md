# By type

## When to use

- The app has few screens and one developer or two.

## Flow

```text
route -> components -> hook (steps) -> api -> HTTP API (rules again)
                         |     |
                         |     +-> utils (rules)
                         v
                     query cache
```

## Folder hierarchy

```text
src/
├── app/         # only the routes and the layouts
├── components/  # the screens and their parts
├── hooks/       # the steps, the cache
├── api/         # HTTP
├── utils/       # the rules, as pure functions
└── constants/   # the theme and fixed values
tests/
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `app/` | The routes | `components/` |
| `components/` | The screens, with no HTTP call | `hooks/`, `utils/`, `constants/` |
| `hooks/` | The state and the calls | `api/`, `utils/` |
| `utils/` | The rules | Nothing of the app |

## Good and Bad

- **Good:** There are few folders, and each file has an obvious place.
- **Bad:** One change touches each folder, and this grows with the app.

## Code

The code is the same as in `feature-folders.md`. Only the folders are different.
