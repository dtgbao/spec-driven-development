# Frontend design approaches

Each file shows the same use case: **cancel an order**. The screen shows the refund before the user cancels.

Business rules:

1. You can cancel only an order that is paid and not shipped.
2. The refund is 100% in the first 24 hours after the order. After that, it is 90%.

## Approaches

The default comes first for each framework.

| Framework | Approach | File | Use it when | State lives in |
|---|---|---|---|---|
| React | Feature folders + query cache (default) | `react/feature-folders.md` | The app has more than a few screens | Query cache |
| React | By type | `react/by-type.md` | The app is small, with one or two developers | Query cache |
| React Native | Feature folders + query cache (default) | `react-native/feature-folders.md` | The app has more than a few screens | Query cache |
| React Native | By type | `react-native/by-type.md` | The app is small, with one or two developers | Query cache |
| Flutter | Feature folders with Riverpod (default) | `flutter/riverpod.md` | The server owns the rules, and each feature has its own data | Provider |
| Flutter | Feature folders with BLoC | `flutter/bloc.md` | The same, and a large team needs one strict pattern | BLoC |
| Flutter | MVVM with Riverpod | `flutter/mvvm-riverpod.md` | Many screens use the same data, or the team follows the official guide | Provider |
| Flutter | MVVM with BLoC | `flutter/mvvm-bloc.md` | The same, and a large team needs one strict pattern | BLoC |
| Flutter | DDD with Riverpod | `flutter/ddd-riverpod.md` | The client owns many rules | Provider |
| Flutter | DDD with BLoC | `flutter/ddd-bloc.md` | The client owns many rules, and a large team needs one strict pattern | BLoC |
| Swift (iOS, macOS) | MVVM by feature (default) | `swift/mvvm.md` | The app has one target | ViewModel |
| Swift (iOS, macOS) | Local packages | `swift/local-packages.md` | There is more than one target or team | ViewModel |
| Kotlin (Android) | MVVM + one-way data flow (default) | `kotlin/mvvm.md` | The app has one module | ViewModel |
| Kotlin (Android) | Modules | `kotlin/modules.md` | The app is large, or the build is slow | ViewModel |
| Electron | One folder for each process (default) | `electron/process-folders.md` | The app is new | SQLite, in the main process |
| Electron | Interface at the root | `electron/root-interface.md` | A web app gets a desktop version | SQLite, in the main process |
| Tauri | One folder for each process (default) | `tauri/process-folders.md` | Only this app uses the Rust code | SQLite, in the Rust core |
| Tauri | Cargo workspace | `tauri/cargo-workspace.md` | A second program uses the Rust code | SQLite, in the Rust core |
| Windows (.NET) | MVVM by feature (default) | `windows/by-feature.md` | The app has more than a few screens | ViewModel |
| Windows (.NET) | MVVM by type | `windows/by-type.md` | The app is small, with one or two developers | ViewModel |

The official Android guide sets the approach for Kotlin. Electron and Tauri set the process model. For the other ones, the community sets it.

## Shared rules

On the backend, the main question is where the rules live. On the frontend, it is where the **state** lives.

```text
state goes down:   API -> repository or cache -> state -> screen
events go up:      screen -> action -> repository -> API
```

**MVVM for a React developer:** a ViewModel is a custom hook that lives outside the component. The screen reads its state and calls its functions. A repository is your API file behind an interface.

**Where does the business logic go?**

```text
screen -> flow (hook, ViewModel, provider, BLoC, service) -> repository or api file -> API
               |
               v
          rule (pure code)
```

| Code | Example |
|---|---|
| **Rule:** pure code, no framework | `quoteCancel(order, now)` gives `allowed` and `refundCents` |
| **Flow:** several steps | Calculate again, stop if the refund changed, call the API |
| **HTTP or SQL** | `cancelOrder(id)` |
| **Screen:** format, show and hide | `Refund: $45.00` |

The idea is the same in all examples, but each community uses a different folder name:

| Framework | Rule | Flow | Names from |
|---|---|---|---|
| React, React Native | `utils/` in the feature | `hooks/` in the feature | Bulletproof React |
| Flutter | `domain/` in the feature | `presentation/` in the feature | Common Flutter projects |
| Flutter with MVVM | `domain/models/`, in the model | `ui/<feature>/view_models/` | Official Flutter guide |
| Flutter with DDD | `domain/<feature>/`, in the entity | `application/<feature>/`, as a use case or a BLoC | Flutter DDD guides |
| Swift | `Models/`, as a method | `Features/` | Common SwiftUI projects |
| Kotlin | `domain/`, as a `UseCase` class | `ui/` | Google's Android guide |
| Electron | `main/services/` | `main/services/` | Common Electron projects |
| Tauri | `src/services/` | `src/services/` | Common Tauri projects |

You can test a rule without a screen or a network. It is like the rules of a game: they stay the same on a board or on a phone.

The refund can change while the screen is open. Thus the flow calculates it again and compares it with the amount that the user saw.

**Who owns the business rule?**

- **React, React Native, Flutter, Swift and Kotlin:** the server. The client uses the rule only to show the result early. A user can change the client, so the server must calculate the rule again. The UI must also handle `409`.
- **Electron and Tauri:** the data is on the computer, so the main process or the Rust core owns the rule. The UI has no rule. It gets the result through IPC.

If the rule changes often, do not copy it to the client. Let the server send `allowed` and `refundCents` with the order.

The examples with a server use this API. It extends the backend examples: you must add the `GET` route, the two new fields and the refund rule.

```text
GET  /orders/{id}         -> 200 {"id": 1, "status": "paid", "totalCents": 5000,
                                  "placedAt": "2026-12-27T08:00:00Z"}
POST /orders/{id}/cancel  -> 200 {"id": 1, "status": "cancelled"} | 404 | 409 (shipped)
```

**What each example contains:** the screen, the flow, the rule, the HTTP or SQL code, the expected errors, a start file and one short test. The examples with a server also have a router. Most real projects have these parts.

**What the code does not show**

- Project files that the tools make, such as `index.html`, `package.json` and `Cargo.toml`.
- Styles and translations. A real app puts the texts for the user in translation files.
- On Android, the `INTERNET` permission and the `Application` class in the manifest.

## Same idea, different names

| Idea | React | Flutter | Swift | Kotlin |
|---|---|---|---|---|
| Screen | Component | Widget | `View` | Composable |
| Local state | `useState` | `setState` | `@State` | `remember` |
| Screen state | Custom hook | `AsyncNotifier` or `Bloc` | `@Observable` class | `ViewModel` + `StateFlow` |
| Rule | Function in `utils/` | Function in `domain/`, or a method on the model (MVVM, DDD) | Method in `Models/` | `UseCase` class in `domain/` |
| Flow with several steps | Custom hook | `AsyncNotifier` or `Bloc`. With DDD and Riverpod, a use case | ViewModel | ViewModel |
| Load on open | `useQuery` | `FutureProvider` or first event | `.task` | `init` + `viewModelScope` |
| Interface | `interface` | `abstract class` | `protocol` | `interface` |
| Async | `Promise` | `Future` | `async` + `Task` | `suspend` + coroutine |
| Dependency injection | Context | Riverpod provider or `RepositoryProvider` | `init`, or `@Environment` | Hilt |
| Implementation of an interface | Usually no interface | `OrderRepositoryImpl`, or `OrderRepositoryRemote` (MVVM) | `DefaultOrderService` | `DefaultOrderRepository` |
| Expected error | `class OrderError extends Error` | `OrderAlreadyShippedException`, or a `sealed` type (MVVM, DDD) | `enum OrderError: LocalizedError` | `OrderAlreadyShippedException` |
| Router | React Router | go_router | `NavigationStack` | Navigation 3 |
| Test | Vitest | `flutter_test`, `bloc_test` | Swift Testing | JUnit |

## Do you need Hexagonal on the frontend?

Usually not. A pure function already isolates the rules. Hexagonal also puts a port in front of each API and database, and that is more code than most apps need.

Use it when the client owns many rules, for example:

- The app must work offline and sync later.
- A desktop app keeps its data on the computer.
- The app has heavy local logic, such as an editor or a design tool.

The two DDD files of Flutter use the same idea: `OrderRepository` is the port, and `OrderRepositoryImpl` is the adapter.

## Compared with real projects

The names and folders were compared with 133 open source projects in December 2026. The numbers are from a text search, so read them as approximate. If the repository already uses the other name of a split, keep it.

| Framework | Projects | Examples | Most common | Split between projects |
|---|---|---|---|---|
| React | 14 | Bulletproof React, Twenty, Langfuse, Documenso | `components`, `hooks`, `lib`, `api`, `utils` | `OrderPage.tsx` or `order-page.tsx` (6 and 6) |
| React Native | 14 | Expensify, Mattermost, Rainbow, Bluesky | `OrderScreen`, `useOrder.ts`, NetInfo | React Navigation (13) or Expo Router (5) |
| Flutter | 29 | Immich, Lichess, AppFlowy, the `bloc` examples | `widgets`, `models`, `data`, `domain`, `Impl` | `features/orders/` (10) or `ui/order/` (7, the MVVM files) |
| Swift | 21 | Ice Cubes, Element X, Bitwarden, WooCommerce | `Views`, `Models`, `Services`, `Networking` | `OrderService` or `OrderServiceProtocol` for the protocol |
| Kotlin | 14 | Now in Android, Bitwarden, Tivi, Pocket Casts | `data`, `ui`, `di`, `OrderUiState` | `DefaultOrderRepository` (5) or `OrderRepositoryImpl` (6) |
| Electron | 21 | VS Code, Signal, Cherry Studio, Hydra | `main`, `renderer`, `services`, `shared` | `orderService.ts`, `OrderService.ts` or `order-service.ts` |
| Tauri | 20 | GitButler, Yaak, Jan, Spacedrive | `commands`, `error.rs`, `lib.rs`, `main.rs` | `services/` (2) or files by subject |
