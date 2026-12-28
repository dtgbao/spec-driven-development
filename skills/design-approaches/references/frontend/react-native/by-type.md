# By type

## When to use

- The app has few screens and one developer or two.

## Flow

```text
route -> screen -> hook (steps) -> api -> HTTP API (rules again)
                     |     |
                     |     +-> utils (rules)
                     v
                 query cache
```

## Folder hierarchy

```text
src/
├── app/         # only the routes and the layouts
├── screens/     # the full screens
├── components/  # the parts of the screens
├── hooks/       # the steps, the cache
├── api/         # one request in each file
├── types/       # the types, the errors
├── utils/       # the rules, as pure functions
├── lib/         # the HTTP client, the native events
└── constants/   # the theme and fixed values
tests/
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `app/` | The routes | `screens/`, `lib/` |
| `screens/` | The screens, with no HTTP call | `components/`, `hooks/`, `types/`, `utils/`, `constants/` |
| `components/` | The parts of the screens | `utils/`, `constants/` |
| `hooks/` | The state and the calls | `api/`, `utils/`, `types/` |
| `api/` | One request in each file | `lib/`, `types/` |
| `utils/` | The rules | `types/` |
| `lib/` | The HTTP client, the native events | Nothing of the app |

## Good and Bad

- **Good:** There are few folders, and each file has an obvious place.
- **Bad:** One change touches each folder, and this grows with the app.

## Code

The code is the same as in `feature-folders.md`. Only the folders are different.
