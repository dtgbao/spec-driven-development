# Local packages

## When to use

- There is more than one app target, more than one team, or a slow build.

## Flow

```text
app target -> feature package -> Domain package (rules)
                    |
                    +-> Data package -> HTTP API (rules again)
```

## Folder hierarchy

```text
<App>/              # the start, connects the packages
Packages/
├── <Feature>/      # the views and their view models
├── Domain/         # the models, with their rules
├── Data/           # HTTP and storage
└── Core/           # shared views and helpers
<App>UITests/
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `<App>/` | The start of the app | Each package |
| `Packages/<Feature>/` | One feature with its tests | `Domain`, `Data`, `Core`. Never another feature |
| `Packages/Domain/` | The rules | Foundation only |
| `Packages/Data/` | The repositories | `Domain` |

## Good and Bad

- **Good:** The compiler refuses an import that the package does not declare.
- **Bad:** Each package has a manifest, and each shared type must be public.

## Code

The code is the same as in `mvvm.md`. Only the folders are different.
