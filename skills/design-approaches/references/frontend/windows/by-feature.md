# MVVM by feature

## When to use

- The app has more than a few screens, or the features change independently.

## Flow

```text
view -> view model (steps, state) -> service -> store or HTTP
 ^          |                           |
 +-- binding+                           +-> App.Core (rules)
```

## Folder hierarchy

```text
src/
├── <App>/
│   ├── Features/
│   │   └── <Feature>/  # the view and its view model
│   ├── Services/       # storage, HTTP, dialogs
│   └── App.xaml        # starts the app
└── <App>.Core/         # the models, with their rules
tests/
└── <App>.Tests/
```

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `Features/<Feature>/` | The view and its view model | `Services/`, `<App>.Core`. Never another feature |
| `Services/` | The outside world, behind interfaces | `<App>.Core` |
| `<App>.Core/` | The rules | No interface library and no storage library |

## Good and Bad

- **Good:** A change of one feature stays in one folder. A test of the rules needs no window.
- **Bad:** There are two projects, and somebody must decide when a part is shared.

## Code

There is no example for Windows. Follow the flow and the table.
