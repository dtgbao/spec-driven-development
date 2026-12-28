# Modules

## When to use

- The app is large, more than one team works on it, or the build is slow.

## Flow

```text
app -> feature module -> core:domain (rules) -> core:data -> HTTP API
             |                                        (rules again)
             +-> core:ui
```

## Folder hierarchy

```text
app/              # starts the app, the navigation
feature/
└── <feature>/    # the screen and its view model
core/
├── domain/       # the rules
├── data/         # models, repositories, HTTP, storage
└── ui/           # the theme and shared parts
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `app/` | The start and the navigation | Each module |
| `feature/<feature>/` | One feature with its tests | `core/`. Never another feature |
| `core/domain/` | The rules | `core/data/` |
| `core/ui/` | Shared parts with no rule | Nothing of the app |

## Good and Bad

- **Good:** Gradle refuses an import that a module does not declare. Only changed modules build again.
- **Bad:** Each module has its own build file.

## Code

The code is the same as in `mvvm.md`. Only the folders are different.
