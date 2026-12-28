# DDD with Riverpod

In MVVM, the rule is a function next to the order. In DDD, the rule is **in** the order. Code calls `order.cancel()`, and the order refuses a wrong change.

This example uses Riverpod, because it also connects the repository interface to its implementation. BLoC works too: many DDD examples put the BLoC in `application/`, and it takes the place of the use case.

## When to use

- The app owns many rules, such as an offline app, a point of sale or a booking app.
- The rules change often, and the team and the business use the same words for them.
- Do not use it when the server owns the rules and the app mostly shows data. Use MVVM.

## Flow

```text
OrderScreen -> CancelOrderNotifier -> CancelOrderUseCase -> Order.cancel (rules)
    ^              (Riverpod)                  |
    |                                          v
    +--- refundProvider, orderProvider -> OrderRepository (interface)
                                               ^
                                               |
                                       OrderRepositoryImpl -> HTTP API (rules again)
```

- **Entity:** `Order` has an id and its own rules.
- **Value object:** `Money` has no id. Two objects with the same amount are equal, and a negative amount is not possible.
- **Direction:** `domain/` imports no other layer. `infrastructure/` implements its interface.

## Folder hierarchy

This layout does not use `shared.md`. `application/` is new, and `infrastructure/` replaces `data/`. The names are common in Flutter DDD guides.

```text
lib/
├── features/
│   └── orders/
│       ├── application/
│       │   └── cancel_order_use_case.dart  # the steps
│       ├── domain/
│       │   ├── money.dart                  # value object
│       │   ├── order.dart                  # entity, rules
│       │   ├── order_failure.dart          # expected errors
│       │   └── order_repository.dart       # interface
│       ├── infrastructure/
│       │   ├── order_dto.dart              # JSON -> entity
│       │   └── order_repository_impl.dart  # HTTP
│       └── presentation/
│           ├── order_providers.dart        # state, dependency injection
│           └── order_screen.dart           # screen
├── routing/
│   └── router.dart                         # routes
├── app.dart                                # MaterialApp
└── main.dart                               # starts the app
test/
└── features/orders/domain/order_test.dart  # test of the rules
```

**Also add, if the app needs them:** `lib/core/` for the theme, the shared widgets and the shared value objects.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `domain/` | Each rule, as a method of its entity | Nothing of the app, no Flutter |
| `application/` | The steps of a use case | `domain/` |
| `infrastructure/` | The implementation of each interface | `domain/` |
| `presentation/` | The screens, and the place that connects the implementations | `application/`, `domain/`, `infrastructure/`, `core/` |
| `routing/`, `app.dart` | The routes and the start | `presentation/` of each feature |

## Good and Bad

- **Good:** all the rules of an order are in one class, and you can test them without Flutter or HTTP.
- **Bad:** many files for one action, and you must convert JSON to entities.

## Names that differ

Some DDD projects write `IOrderRepository` for the interface. Some put all four layers directly in `lib/`, with a folder for each feature inside. Some return `Either<OrderFailure, Order>` from the `fpdart` package and do not throw.

## Code

Use case: cancel an order, and show the refund first.

### `lib/features/orders/domain/money.dart`

```dart
import 'package:equatable/equatable.dart';

class Money extends Equatable {            // value object: no id, only a value
  Money(this.cents) {
    if (cents < 0) throw ArgumentError.value(cents, 'cents'); // never a wrong value
  }

  final int cents;

  Money percent(int value) => Money(cents * value ~/ 100);

  @override                                // two objects with the same cents are equal
  List<Object?> get props => [cents];

  @override
  String toString() => '\$${(cents / 100).toStringAsFixed(2)}';
}
```

### `lib/features/orders/domain/order_failure.dart`

```dart
sealed class OrderFailure implements Exception {} // all the reasons that the domain knows

final class OrderCannotBeCancelled extends OrderFailure {}

final class RefundChanged extends OrderFailure {}
```

### `lib/features/orders/domain/order.dart`

```dart
import 'money.dart';
import 'order_failure.dart';

enum OrderStatus { paid, shipped, cancelled }

class Order {                              // entity: it has an id and its own rules
  const Order({
    required this.id,
    required this.status,
    required this.total,
    required this.placedAt,
  });

  final int id;
  final OrderStatus status;
  final Money total;
  final DateTime placedAt;

  bool get canCancel => status == OrderStatus.paid;

  Money refundAt(DateTime now) {
    final isNew = now.difference(placedAt) <= const Duration(hours: 24);
    return total.percent(isNew ? 100 : 90);
  }

  // All the rules are here. The use case does not repeat them.
  Order cancel({required Money shownRefund, required DateTime now}) {
    if (!canCancel) throw OrderCannotBeCancelled();
    if (refundAt(now) != shownRefund) throw RefundChanged();
    return Order(id: id, status: OrderStatus.cancelled, total: total, placedAt: placedAt);
  }
}
```

### `lib/features/orders/domain/order_repository.dart`

```dart
import 'order.dart';

abstract class OrderRepository {           // the domain says what it needs
  Future<Order> getOrder(int id);
  Future<void> cancelOrder(int id);
}
```

### `lib/features/orders/application/cancel_order_use_case.dart`

```dart
import '../domain/money.dart';
import '../domain/order.dart';
import '../domain/order_repository.dart';

class CancelOrderUseCase {                 // the steps, but no rules
  CancelOrderUseCase(this._orderRepository, {DateTime Function() now = DateTime.now})
      : _now = now;

  final OrderRepository _orderRepository;
  final DateTime Function() _now;

  Future<void> call(Order order, {required Money shownRefund}) async {
    order.cancel(shownRefund: shownRefund, now: _now()); // 1. the entity checks the rules
    await _orderRepository.cancelOrder(order.id);        // 2. the server decides
  }
}
```

### `lib/features/orders/infrastructure/order_dto.dart`

```dart
import '../domain/money.dart';
import '../domain/order.dart';

class OrderDto {                           // the shape of the JSON
  OrderDto.fromJson(Map<String, dynamic> json)
      : id = json['id'] as int,
        status = json['status'] as String,
        totalCents = json['totalCents'] as int,
        placedAt = json['placedAt'] as String;

  final int id;
  final String status;
  final int totalCents;
  final String placedAt;

  Order toDomain() => Order(
        id: id,
        status: OrderStatus.values.byName(status),
        total: Money(totalCents),
        placedAt: DateTime.parse(placedAt),
      );
}
```

### `lib/features/orders/infrastructure/order_repository_impl.dart`

```dart
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../domain/order.dart';
import '../domain/order_failure.dart';
import '../domain/order_repository.dart';
import 'order_dto.dart';

class OrderRepositoryImpl implements OrderRepository {
  OrderRepositoryImpl(this._client, this._host);

  final http.Client _client;
  final String _host;

  @override
  Future<Order> getOrder(int id) async {
    final response = _check(await _client.get(Uri.https(_host, '/orders/$id')));
    return OrderDto.fromJson(jsonDecode(response.body) as Map<String, dynamic>).toDomain();
  }

  @override
  Future<void> cancelOrder(int id) async =>
      _check(await _client.post(Uri.https(_host, '/orders/$id/cancel')));

  // The domain does not know HTTP codes.
  http.Response _check(http.Response response) => switch (response.statusCode) {
        >= 200 && < 300 => response,
        409 => throw OrderCannotBeCancelled(),
        final code => throw http.ClientException('HTTP $code'),
      };
}
```

### `lib/features/orders/presentation/order_providers.dart`

```dart
import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../application/cancel_order_use_case.dart';
import '../domain/money.dart';
import '../domain/order.dart';
import '../domain/order_repository.dart';
import '../infrastructure/order_repository_impl.dart';

// Dependency injection: only this file knows the implementation.
final orderRepositoryProvider = Provider<OrderRepository>((ref) {
  final client = http.Client();
  ref.onDispose(client.close);
  return OrderRepositoryImpl(client, 'api.example.com');
});

final orderProvider = FutureProvider.autoDispose.family<Order, int>(
  (ref, id) => ref.watch(orderRepositoryProvider).getOrder(id),
);

// The refund that the screen shows. It is null when the user cannot cancel.
final refundProvider = Provider.autoDispose.family<Money?, int>((ref, id) {
  final order = ref.watch(orderProvider(id)).value;
  return order != null && order.canCancel ? order.refundAt(DateTime.now()) : null;
});

final cancelOrderProvider = AsyncNotifierProvider.autoDispose
    .family<CancelOrderNotifier, void, int>(CancelOrderNotifier.new);

class CancelOrderNotifier extends AsyncNotifier<void> { // state only, no rules
  CancelOrderNotifier(this.id);

  final int id;

  @override
  FutureOr<void> build() {}                // no work at the start

  Future<void> cancelOrder(Order order, Money shownRefund) async {
    if (state.isLoading) return;           // ignores a double tap
    state = const AsyncLoading();
    final useCase = CancelOrderUseCase(ref.read(orderRepositoryProvider));
    final result = await AsyncValue.guard(
      () => useCase(order, shownRefund: shownRefund),
    );
    if (!ref.mounted) return;              // the user closed the screen
    ref.invalidate(orderProvider(id));     // loads the order again
    state = result;
  }
}
```

### `lib/features/orders/presentation/order_screen.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../domain/order_failure.dart';
import 'order_providers.dart';

class OrderScreen extends ConsumerWidget {
  const OrderScreen({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final order = ref.watch(orderProvider(id));
    final refund = ref.watch(refundProvider(id));
    final cancel = ref.watch(cancelOrderProvider(id));
    final isLoading = order.isLoading || cancel.isLoading;

    return Scaffold(
      body: SafeArea(
        child: switch (order) {
          AsyncValue(:final value?) => Column(
              children: [
                Text('Order #$id: ${value.status.name}'),
                if (refund != null) Text('Refund: $refund'), // Money formats itself
                FilledButton(
                  onPressed: refund != null && !isLoading
                      ? () => ref.read(cancelOrderProvider(id).notifier).cancelOrder(value, refund)
                      : null,
                  child: const Text('Cancel order'),
                ),
                if (cancel.hasError && !cancel.isLoading)
                  Text(switch (cancel.error) {
                    OrderCannotBeCancelled() => 'You cannot cancel this order',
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

### `lib/routing/router.dart`

```dart
import 'package:go_router/go_router.dart';

import '../features/orders/presentation/order_screen.dart';

final router = GoRouter(
  initialLocation: '/orders/1',
  routes: [
    GoRoute(
      path: '/orders/:id',
      builder: (context, state) =>
          OrderScreen(id: int.parse(state.pathParameters['id']!)),
    ),
  ],
);
```

### `lib/app.dart`

```dart
import 'package:material_ui/material_ui.dart';

import 'routing/router.dart';

class App extends StatelessWidget {
  const App({super.key});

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

### `test/features/orders/domain/order_test.dart`

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:orders/features/orders/domain/money.dart';
import 'package:orders/features/orders/domain/order.dart';
import 'package:orders/features/orders/domain/order_failure.dart';

void main() {
  final placedAt = DateTime.utc(2026, 12, 27, 8);
  final order =
      Order(id: 1, status: OrderStatus.paid, total: Money(5000), placedAt: placedAt);
  final later = placedAt.add(const Duration(hours: 25));

  test('cancels when the user saw the correct refund', () {
    final cancelled = order.cancel(shownRefund: Money(4500), now: later);
    expect(cancelled.status, OrderStatus.cancelled);
  });

  test('refuses an old refund', () {
    expect(
      () => order.cancel(shownRefund: Money(5000), now: later),
      throwsA(isA<RefundChanged>()),
    );
  });
}
```
