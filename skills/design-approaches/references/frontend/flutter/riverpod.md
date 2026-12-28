# Feature folders with Riverpod

A `FutureProvider` is like `useQuery`, and an `AsyncNotifier` is like `useMutation`.

## When to use

- Most of the state comes from the server.
- The team knows TanStack Query.
- You want little code for each screen.

## Flow

```text
router -> OrderScreen -> cancelOrderProvider (flow) -> OrderRepository -> OrderApi -> HTTP API (rules again)
              ^               |         |                    ^
              |               v         v (invalidate)       |
              |       quoteCancel    orderProvider ----------+
              |         (rules)         |
              |                         v
              +--------------- cancelQuoteProvider -> quoteCancel (rules)
```

`cancelQuoteProvider` depends on `orderProvider`, so the quote changes when the order changes. After a failed load, Riverpod tries again automatically.

## Folder hierarchy

```text
lib/
├── features/
│   └── orders/
│       ├── data/                           # in `shared.md`
│       │   ├── order_api.dart              # HTTP
│       │   ├── order_repository.dart       # interface
│       │   └── order_repository_impl.dart  # HTTP answer -> model
│       ├── domain/                         # in `shared.md`
│       │   ├── cancel_quote.dart           # rules
│       │   └── order.dart                  # model
│       └── presentation/
│           ├── order_providers.dart        # flow, state, dependency injection
│           └── order_screen.dart           # screen
├── routing/
│   └── router.dart                         # routes
├── app.dart                                # MaterialApp
└── main.dart                               # starts the app
test/
└── features/
    └── orders/
        └── domain/
            └── cancel_quote_test.dart      # in `shared.md`
```

**Also add, if the app needs them:** `lib/core/` for the theme, the shared widgets and the shared models.

**Larger projects also have:** `@riverpod` to make the providers with `build_runner` (about half of the Riverpod projects), and `freezed` or `json_serializable` to make the model code.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `features/<feature>/presentation/` | The screen and its state | `domain/`, `data/`, `core/`. Only `order_providers.dart` knows the implementation |
| `features/<feature>/domain/` | The rules, as pure functions | Nothing of the app, no Flutter |
| `features/<feature>/data/` | HTTP, and the source of the data | `domain/` |
| `routing/`, `app.dart` | The routes and the start | `presentation/` of each feature |
| `core/` | The theme and the shared parts | Nothing of a feature |

## Good and Bad

- **Good:** loading, error and data are in one type, and dependency injection is included.
- **Bad:** providers are global variables, so it is easy to connect too many of them.

## Code

Use case: cancel an order, and show the refund first. The files of `data/` and `domain/`, and the test, are in `shared.md`.

The class name of a notifier can also end with `Controller`. Both names are common.

### `lib/features/orders/presentation/order_providers.dart`

```dart
import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../data/order_api.dart';
import '../data/order_repository.dart';
import '../data/order_repository_impl.dart';
import '../domain/cancel_quote.dart';
import '../domain/order.dart';

// Dependency injection.
final orderRepositoryProvider = Provider<OrderRepository>((ref) {
  final client = http.Client();
  ref.onDispose(client.close);
  return OrderRepositoryImpl(OrderApi(client));
});

// Like useQuery. The id is part of the key.
final orderProvider = FutureProvider.autoDispose.family<Order, int>(
  (ref, id) => ref.watch(orderRepositoryProvider).getOrder(id),
);

// Like `select`: applies the rule each time the order changes.
final cancelQuoteProvider = Provider.autoDispose.family<CancelQuote?, int>((ref, id) {
  final order = ref.watch(orderProvider(id)).value;
  return order == null ? null : quoteCancel(order, .now());
});

class const RefundChangedException() implements Exception;

// Like useMutation. The flow with several steps is here.
final cancelOrderProvider = AsyncNotifierProvider.autoDispose
    .family<CancelOrderNotifier, void, int>(CancelOrderNotifier.new);

class CancelOrderNotifier(final int id) extends AsyncNotifier<void> {
  @override
  FutureOr<void> build() {} // no work at the start

  Future<void> cancelOrder(Order order, CancelQuote shown) async {
    if (state.isLoading) return; // ignores a double tap
    state = const AsyncLoading();
    // `guard` changes an exception to AsyncError.
    final result = await AsyncValue.guard(() async {
      final quote = quoteCancel(order, .now()); // 1. calculate again
      // 2. stop if it changed
      if (quote.refundCents != shown.refundCents) throw const RefundChangedException();
      await ref.read(orderRepositoryProvider).cancelOrder(id); // 3. the server decides
    });
    if (!ref.mounted) return; // the user closed the screen
    ref.invalidate(orderProvider(id)); // 4. load again
    state = result;
  }
}
```

### `lib/features/orders/presentation/order_screen.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../data/order_repository.dart';
import 'order_providers.dart';

// ConsumerWidget gives you `ref`.
class const OrderScreen({super.key, required final int id}) extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final order = ref.watch(orderProvider(id)); // watch: builds again on a change
    final quote = ref.watch(cancelQuoteProvider(id));
    final cancel = ref.watch(cancelOrderProvider(id));
    final isLoading = order.isLoading || cancel.isLoading;

    return Scaffold(
      body: SafeArea(
        child: switch (order) {
          AsyncValue(:final value?) when quote != null => Column(
            children: [
              Text('Order #$id: ${value.status.name}'),
              if (quote.allowed) Text('Refund: \$${(quote.refundCents / 100).toStringAsFixed(2)}'),
              FilledButton(
                // null disables the button
                onPressed: quote.allowed && !isLoading
                    ? () => ref.read(cancelOrderProvider(id).notifier).cancelOrder(value, quote)
                    : null,
                child: const Text('Cancel order'),
              ),
              if (cancel.hasError && !cancel.isLoading)
                Text(switch (cancel.error) {
                  OrderAlreadyShippedException() => 'Order already shipped',
                  RefundChangedException() => 'The refund changed. Check the new amount.',
                  _ => 'Try again',
                }),
            ],
          ),
          AsyncValue(hasError: true) => const Text('Cannot load the order.'),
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

import '../features/orders/presentation/order_screen.dart';

final router = GoRouter(
  initialLocation: '/orders/1',
  routes: [
    GoRoute(
      path: '/orders/:id',
      builder: (context, state) => OrderScreen(id: .parse(state.pathParameters['id']!)),
    ),
  ],
);
```

### `lib/app.dart`

```dart
import 'package:material_ui/material_ui.dart';

import 'routing/router.dart';

class const App({super.key}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => MaterialApp.router(routerConfig: router);
}
```

### `lib/main.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'app.dart';

void main() {
  runApp(const ProviderScope(child: App())); // ProviderScope is like QueryClientProvider
}
```
