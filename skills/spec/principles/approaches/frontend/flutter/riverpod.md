# MVVM with Riverpod

A `FutureProvider` is like `useQuery`, and an `AsyncNotifier` is like `useMutation`.

## When to use

- Most of the state comes from the server.
- The team knows TanStack Query.
- You want little code for each screen.

## Flow

```text
OrderScreen -> cancelOrderProvider (flow) -> OrderRepository -> OrderApi -> HTTP API (rules again)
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
├── data/                         # shared files
│   ├── repositories/
│   │   └── order_repository.dart
│   └── services/
│       └── order_api.dart
├── domain/                       # shared files
│   ├── cancel_quote.dart         # rules
│   └── order.dart                # model
├── ui/
│   └── order/
│       ├── order_providers.dart  # flow, state, dependency injection
│       └── order_screen.dart     # screen
└── main.dart                     # starts the app
```

**Also add, if the app needs them:** `lib/ui/core/` for the theme and the shared widgets, and `test/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `ui/<feature>/` | The screen and its state | `domain/`, `data/repositories/`, `ui/core/`. `data/services/` only to build a repository |
| `domain/` | The rules, as pure functions | Nothing of the app, no Flutter |
| `data/repositories/` | The source of the data | `domain/`, `data/services/` |
| `data/services/` | HTTP and storage | Nothing of the app |

## Good and Bad

- **Good:** loading, error and data are in one type, and dependency injection is included.
- **Bad:** providers are global variables, so it is easy to connect too many of them.

## Code

Use case: cancel an order, and show the refund first. The files of `data/` and `domain/` are in `shared.md`.

### `lib/ui/order/order_providers.dart`

```dart
import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../../data/repositories/order_repository.dart';
import '../../data/services/order_api.dart';
import '../../domain/cancel_quote.dart';
import '../../domain/order.dart';

final orderRepositoryProvider = Provider<OrderRepository>((ref) { // dependency injection
  final client = http.Client();
  ref.onDispose(client.close);
  return ApiOrderRepository(OrderApi(client, 'api.example.com'));
});

// Like useQuery. The id is part of the key.
final orderProvider = FutureProvider.autoDispose.family<Order, int>(
  (ref, id) => ref.watch(orderRepositoryProvider).get(id),
);

// Like `select`: applies the rule each time the order changes.
final cancelQuoteProvider = Provider.autoDispose.family<CancelQuote?, int>((ref, id) {
  final order = ref.watch(orderProvider(id)).value;
  return order == null ? null : quoteCancel(order, DateTime.now());
});

class RefundChanged implements Exception {}

// Like useMutation. The flow with several steps is here.
final cancelOrderProvider =
    AsyncNotifierProvider.autoDispose.family<CancelOrder, void, int>(CancelOrder.new);

class CancelOrder extends AsyncNotifier<void> {
  CancelOrder(this.id);

  final int id;

  @override
  FutureOr<void> build() {}                // no work at the start

  Future<void> run(Order order, CancelQuote shown) async {
    if (state.isLoading) return;           // ignores a double tap
    state = const AsyncLoading();
    final result = await AsyncValue.guard(() async { // changes an exception to AsyncError
      final quote = quoteCancel(order, DateTime.now());                  // 1. calculate again
      if (quote.refundCents != shown.refundCents) throw RefundChanged(); // 2. stop if it changed
      await ref.read(orderRepositoryProvider).cancel(id);                // 3. the server decides
    });
    if (!ref.mounted) return;              // the user closed the screen
    ref.invalidate(orderProvider(id));     // 4. load again
    state = result;
  }
}
```

### `lib/ui/order/order_screen.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../data/repositories/order_repository.dart';
import 'order_providers.dart';

class OrderScreen extends ConsumerWidget { // ConsumerWidget gives you `ref`
  const OrderScreen({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final order = ref.watch(orderProvider(id)); // watch: builds again on a change
    final quote = ref.watch(cancelQuoteProvider(id));
    final cancel = ref.watch(cancelOrderProvider(id));
    final busy = order.isLoading || cancel.isLoading;

    return Scaffold(
      body: SafeArea(
        child: switch (order) {
          AsyncValue(:final value?) when quote != null => Column(
              children: [
                Text('Order #$id: ${value.status.name}'),
                if (quote.allowed)
                  Text('Refund: \$${(quote.refundCents / 100).toStringAsFixed(2)}'),
                FilledButton(              // onPressed: null disables the button
                  onPressed: quote.allowed && !busy
                      ? () => ref.read(cancelOrderProvider(id).notifier).run(value, quote)
                      : null,
                  child: const Text('Cancel order'),
                ),
                if (cancel.hasError && !cancel.isLoading)
                  Text(switch (cancel.error) {
                    OrderAlreadyShipped() => 'Order already shipped',
                    RefundChanged() => 'The refund changed. Check the new amount.',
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

### `lib/main.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'ui/order/order_screen.dart';

void main() {
  runApp(                                  // ProviderScope is like QueryClientProvider
    const ProviderScope(child: MaterialApp(home: OrderScreen(id: 1))),
  );
}
```
