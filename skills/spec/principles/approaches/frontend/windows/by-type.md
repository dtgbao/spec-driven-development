# MVVM by type

## When to use

- The app has few screens and one developer or two.

## Flow

```text
view -> view model (steps, state) -> service -> store or HTTP
 ^          |
 +-- binding+-> model (rules)
```

## Folder hierarchy

```text
src/
└── <App>/
    ├── Views/       # the windows and the pages
    ├── ViewModels/  # the state and the steps
    ├── Models/      # the models, with their rules
    ├── Services/    # storage, HTTP, dialogs
    └── App.xaml     # starts the app
tests/
└── <App>.Tests/
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `Views/` | The screens | `ViewModels/` |
| `ViewModels/` | The state and the steps | `Models/`, `Services/` |
| `Models/` | The rules | Nothing of the app |
| `Services/` | The outside world | `Models/` |

## Good and Bad

- **Good:** There is one project, and most examples have this form.
- **Bad:** One change touches each folder, and this grows with the app.

## Code

There is no example for Windows. Follow the flow and the table.
