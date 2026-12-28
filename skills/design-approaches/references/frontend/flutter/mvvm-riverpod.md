# MVVM with Riverpod

This is the architecture of the official Flutter guide. An `AsyncNotifier` is the view model, and the providers connect the layers. `mvvm-shared.md` explains the layers.

## When to use

- Many screens use the same data, so a repository does not belong to one feature.
- The team wants the structure of the official guide.
- You want little code for each screen.

## Flow

```text
router -> OrderScreen (view)
            |      ^
   cancel() |      | OrderUiState
            v      |
          OrderViewModel --> Order.refundCentsAt (rule)
            |      ^
            v      | Result<Order>
          OrderRepository (interface)
            |      ^
            v      | Result<OrderApiModel>
          ApiClient (service) --> HTTP API (rules again)
```

A method of the view model, such as `cancel()`, is a **command** of the guide. `AsyncValue` shows if it runs. After a failed load, Riverpod tries again automatically.

## Folder hierarchy

```text
lib/
├── config/
│   └── dependencies.dart                     # providers of the services and repositories
├── data/                                     # by type, in `mvvm-shared.md`
│   ├── repositories/
│   │   └── order/
│   │       ├── order_repository.dart         # interface
│   │       └── order_repository_remote.dart  # API model -> model
│   └── services/
│       └── api/
│           ├── api_client.dart               # HTTP
│           └── model/
│               └── order/
│                   └── order_api_model.dart  # the form of the JSON
├── domain/                                   # in `mvvm-shared.md`
│   └── models/
│       └── order/
│           ├── order.dart                    # model, with the rule
│           └── order_exception.dart          # expected errors
├── routing/
│   ├── router.dart                           # path -> screen
│   └── routes.dart                           # the paths, in `mvvm-shared.md`
├── ui/                                       # by feature
│   └── order/
│       ├── view_models/
│       │   └── order_viewmodel.dart          # UI state and commands
│       └── widgets/
│           ├── order_error_message.dart      # error -> text, in `mvvm-shared.md`
│           └── order_screen.dart             # view
├── utils/
│   └── result.dart                           # in `mvvm-shared.md`
└── main.dart                                 # starts the app
test/                                         # the same folders as `lib/`
├── data/
│   └── repositories/
│       └── order/
│           └── order_repository_remote_test.dart
├── domain/
│   └── models/
│       └── order/
│           └── order_test.dart
└── ui/
    └── order/
        └── order_viewmodel_test.dart
testing/
└── fakes/
    └── repositories/
        └── fake_order_repository.dart
```

**Also add, if the app needs them:** `lib/ui/core/` for the theme and the shared widgets, `lib/domain/use_cases/`, and `main_development.dart` and `main_staging.dart`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `ui/<feature>/widgets/` | The view | Its view model, `domain/models/`, `ui/core/` |
| `ui/<feature>/view_models/` | The UI state and the commands | `domain/`, the interfaces of `data/repositories/`, `config/` |
| `domain/` | The models, the rules and the use cases | `utils/`. A use case can also import the repository interfaces |
| `data/repositories/` | The source of each type of data | `data/services/`, `domain/models/`. No other repository |
| `data/services/` | HTTP, database or platform | `utils/` |
| `config/`, `routing/` | The connections and the routes | All layers |

## Good and Bad

- **Good:** each part has one task and few inputs, so a test needs only one fake. New team members know the structure from the official guide.
- **Bad:** one feature is in `ui/`, `data/` and `domain/`, so a change touches more folders. Small apps get too many files.

## Code

Use case: cancel an order, and show the refund first. The files of `data/`, `domain/` and `utils/`, the texts of the errors and the fake are in `mvvm-shared.md`.

- **One view, one view model.** The guide gives the view model to the view as an argument. With Riverpod, the view reads the one provider of its view model.
- **`ref.watch`** is for `build`, and **`ref.read`** is for a command.
- **`Ref.mounted`** is necessary after each `await` of a command, because the user can close the screen.
- **A provider only reads.** A change of data is always a command, never the `build` of a provider.
- **State of one widget,** such as the text of a field, stays in the widget.

### `lib/config/dependencies.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../data/repositories/order/order_repository.dart';
import '../data/repositories/order/order_repository_remote.dart';
import '../data/services/api/api_client.dart';

// Only a repository reads this provider.
final apiClientProvider = Provider((ref) {
  final client = ApiClient(http.Client());
  ref.onDispose(client.close);
  return client;
});

// The type is the interface. A test replaces this provider.
final orderRepositoryProvider = Provider<OrderRepository>(
  (ref) => OrderRepositoryRemote(ref.watch(apiClientProvider)),
);

final clockProvider = Provider<DateTime Function()>((ref) => DateTime.now);
```

### `lib/ui/order/view_models/order_viewmodel.dart`

```dart
import 'package:equatable/equatable.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../config/dependencies.dart';
import '../../../domain/models/order/order.dart';
import '../../../domain/models/order/order_exception.dart';
import '../../../utils/result.dart';

final orderViewModelProvider = AsyncNotifierProvider.autoDispose
    .family<OrderViewModel, OrderUiState, int>(OrderViewModel.new);

// An immutable snapshot: all that the view shows.
final class const OrderUiState({
  required final Order order,
  final int? refundCents, // null when the user cannot cancel
  final Exception? error, // of the last cancel
}) extends Equatable {
  @override
  List<Object?> get props => [order, refundCents, error];
}

class OrderViewModel(final int orderId) extends AsyncNotifier<OrderUiState> {
  @override
  Future<OrderUiState> build() async =>
      switch (await ref.watch(orderRepositoryProvider).getOrder(orderId)) {
        Ok(:final value) => _show(value),
        Error(:final error) => throw error, // becomes an `AsyncError`
      };

  // A command: the view calls it.
  Future<void> cancel() async {
    final shown = state.value;
    if (shown == null || shown.refundCents == null || state.isLoading) return; // double tap
    final order = shown.order;
    if (order.refundCentsAt(_now) != shown.refundCents) {
      state = AsyncData(_show(order, const RefundChangedException()));
      return;
    }

    final repository = ref.read(orderRepositoryProvider);
    state = const AsyncLoading(); // the view keeps the old value
    final result = await repository.cancelOrder(order);
    final next = switch (result) {
      Ok(:final value) => (value, null),
      Error(:final error) => switch (await repository.getOrder(orderId)) {
        Ok(:final value) => (value, error), // the order can be shipped now
        Error() => (order, error), // no network: the old order stays
      },
    };
    if (!ref.mounted) return; // the user closed the screen
    state = AsyncData(_show(next.$1, next.$2));
  }

  DateTime get _now => ref.read(clockProvider)();

  OrderUiState _show(Order order, [Exception? error]) =>
      OrderUiState(order: order, refundCents: order.refundCentsAt(_now), error: error);
}
```

### `lib/ui/order/widgets/order_screen.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../view_models/order_viewmodel.dart';
import 'order_error_message.dart';

class const OrderScreen({super.key, required final int orderId}) extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(orderViewModelProvider(orderId));
    return Scaffold(
      body: SafeArea(
        child: switch (state) {
          AsyncValue(value: OrderUiState(:final order, :final refundCents, :final error)) => Column(
            children: [
              Text('Order #${order.id}: ${order.status.name}'),
              if (refundCents != null) Text('Refund: \$${(refundCents / 100).toStringAsFixed(2)}'),
              FilledButton(
                onPressed: refundCents != null && !state.isLoading
                    ? ref.read(orderViewModelProvider(orderId).notifier).cancel
                    : null,
                child: const Text('Cancel order'),
              ),
              if (error != null && !state.isLoading) Text(error.message),
            ],
          ),
          AsyncValue(error: final Exception error) => Text(error.message), // the load failed
          _ => const CircularProgressIndicator(),
        },
      ),
    );
  }
}
```

### `lib/routing/router.dart`

```dart
import 'package:go_router/go_router.dart';

import '../ui/order/widgets/order_screen.dart';
import 'routes.dart';

final router = GoRouter(
  initialLocation: Routes.orderWithId(1),
  routes: [
    GoRoute(
      path: Routes.order,
      builder: (context, state) => OrderScreen(orderId: .parse(state.pathParameters['id']!)),
    ),
  ],
);
```

### `lib/main.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'routing/router.dart';

void main() => runApp(const ProviderScope(child: MainApp()));

class const MainApp({super.key}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => MaterialApp.router(routerConfig: router);
}
```

### `test/ui/order/order_viewmodel_test.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:orders/config/dependencies.dart';
import 'package:orders/domain/models/order/order.dart';
import 'package:orders/domain/models/order/order_exception.dart';
import 'package:orders/ui/order/view_models/order_viewmodel.dart';

import '../../../testing/fakes/repositories/fake_order_repository.dart';

void main() {
  test('stops when the refund changed', () async {
    final placedAt = DateTime.utc(2026, 12, 27, 8);
    final order = Order(id: 1, status: .paid, totalCents: 5000, placedAt: placedAt);
    final repository = FakeOrderRepository(order);
    var now = placedAt;
    final container = ProviderContainer.test(
      overrides: [
        orderRepositoryProvider.overrideWithValue(repository),
        clockProvider.overrideWithValue(() => now),
      ],
    );
    final viewModel = orderViewModelProvider(1);
    container.listen(viewModel, (_, _) {}); // keeps the provider alive, as a screen does
    await container.read(viewModel.future); // the user sees 100%

    now = placedAt.add(const Duration(hours: 25)); // the refund is now 90%
    await container.read(viewModel.notifier).cancel();

    expect(
      container.read(viewModel).value,
      OrderUiState(order: order, refundCents: 4500, error: const RefundChangedException()),
    );
    expect(repository.cancelCalls, 0);
  });
}
```
