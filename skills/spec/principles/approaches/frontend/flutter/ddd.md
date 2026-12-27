# DDD with Riverpod

In MVVM, the rule is a function next to the order. In DDD, the rule is **in** the order. Code calls `order.cancel()`, and the order refuses a wrong change.

This example uses Riverpod, because it also connects the repository interface to its implementation. BLoC works too.

## When to use

- The app owns many rules, such as an offline app, a point of sale or a booking app.
- The rules change often, and the team and the business use the same words for them.
- Do not use it when the server owns the rules and the app mostly shows data. Use MVVM.

## Flow

```text
OrderScreen -> CancelOrderController -> CancelOrder (use case) -> Order.cancel (rules)
    ^              (Riverpod)                  |
    |                                          v
    +--- refundProvider, orderProvider -> OrderRepository (interface)
                                               ^
                                               |
                                       ApiOrderRepository -> HTTP API (rules again)
```

- **Entity:** `Order` has an id and its own rules.
- **Value object:** `Money` has no id. Two objects with the same amount are equal, and a negative amount is not possible.
- **Direction:** `domain/` imports no other layer. `infrastructure/` implements its interface.

## Folder hierarchy

This layout does not use `shared.md`. Each feature has four layers, with the names that are common in Flutter DDD guides.

```text
lib/
├── features/
│   └── orders/
│       ├── application/
│       │   └── cancel_order.dart          # use case: the steps
│       ├── domain/
│       │   ├── money.dart                 # value object
│       │   ├── order.dart                 # entity, rules
│       │   └── order_repository.dart      # interface
│       ├── infrastructure/
│       │   ├── api_order_repository.dart  # HTTP
│       │   └── order_dto.dart             # JSON -> entity
│       └── presentation/
│           ├── order_providers.dart       # state, dependency injection
│           └── order_screen.dart          # screen
└── main.dart                              # starts the app
```

**Also add, if the app needs them:** `lib/core/` for the theme and the shared widgets, and `test/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `domain/` | Each rule, as a method of its entity | Nothing of the app, no Flutter |
| `application/` | The steps of a use case | `domain/` |
| `infrastructure/` | The implementation of each interface | `domain/` |
| `presentation/` | The screens, and the place that connects the implementations | `application/`, `domain/`, `infrastructure/`, `core/` |

## Good and Bad

- **Good:** all the rules of an order are in one class, and you can test them without Flutter or HTTP.
- **Bad:** many files for one action, and you must convert JSON to entities.

## With BLoC

Many DDD examples put the BLoC in `application/`, and it takes the place of the use case.

## Code

Use case: cancel an order, and show the refund first.

### `lib/features/orders/domain/money.dart`

```dart
class Money {                              // value object: no id, only a value
  Money(this.cents) {
    if (cents < 0) throw ArgumentError.value(cents, 'cents'); // never a wrong value
  }

  final int cents;

  Money percent(int value) => Money(cents * value ~/ 100);

  @override
  bool operator ==(Object other) => other is Money && other.cents == cents;

  @override
  int get hashCode => cents.hashCode;

  @override
  String toString() => '\$${(cents / 100).toStringAsFixed(2)}';
}
```

### `lib/features/orders/domain/order.dart`

```dart
import 'money.dart';

enum OrderStatus { paid, shipped, cancelled }

class OrderCannotBeCancelled implements Exception {}

class RefundChanged implements Exception {}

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

abstract interface class OrderRepository { // the domain says what it needs
  Future<Order> get(int id);
  Future<void> cancel(int id);
}
```

### `lib/features/orders/application/cancel_order.dart`

```dart
import '../domain/money.dart';
import '../domain/order.dart';
import '../domain/order_repository.dart';

class CancelOrder {                        // use case: the steps, but no rules
  CancelOrder(this._orders, {DateTime Function() now = DateTime.now}) : _now = now;

  final OrderRepository _orders;
  final DateTime Function() _now;

  Future<void> call(Order order, {required Money shownRefund}) async {
    order.cancel(shownRefund: shownRefund, now: _now()); // 1. the entity checks the rules
    await _orders.cancel(order.id);                      // 2. the server decides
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

### `lib/features/orders/infrastructure/api_order_repository.dart`

```dart
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../domain/order.dart';
import '../domain/order_repository.dart';
import 'order_dto.dart';

class ApiOrderRepository implements OrderRepository {
  ApiOrderRepository(this._client, this._host);

  final http.Client _client;
  final String _host;

  @override
  Future<Order> get(int id) async {
    final response = _check(await _client.get(Uri.https(_host, '/orders/$id')));
    return OrderDto.fromJson(jsonDecode(response.body) as Map<String, dynamic>).toDomain();
  }

  @override
  Future<void> cancel(int id) async =>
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

import '../application/cancel_order.dart';
import '../domain/money.dart';
import '../domain/order.dart';
import '../domain/order_repository.dart';
import '../infrastructure/api_order_repository.dart';

// Connects the interface to the implementation. Only this provider knows the API class.
final orderRepositoryProvider = Provider<OrderRepository>((ref) {
  final client = http.Client();
  ref.onDispose(client.close);
  return ApiOrderRepository(client, 'api.example.com');
});

final orderProvider = FutureProvider.autoDispose.family<Order, int>(
  (ref, id) => ref.watch(orderRepositoryProvider).get(id),
);

// The refund that the screen shows. It is null when the user cannot cancel.
final refundProvider = Provider.autoDispose.family<Money?, int>((ref, id) {
  final order = ref.watch(orderProvider(id)).value;
  return order != null && order.canCancel ? order.refundAt(DateTime.now()) : null;
});

final cancelOrderProvider = AsyncNotifierProvider.autoDispose
    .family<CancelOrderController, void, int>(CancelOrderController.new);

class CancelOrderController extends AsyncNotifier<void> { // state only, no rules
  CancelOrderController(this.id);

  final int id;

  @override
  FutureOr<void> build() {}                // no work at the start

  Future<void> run(Order order, Money shownRefund) async {
    if (state.isLoading) return;           // ignores a double tap
    state = const AsyncLoading();
    final cancelOrder = CancelOrder(ref.read(orderRepositoryProvider));
    final result = await AsyncValue.guard(
      () => cancelOrder(order, shownRefund: shownRefund), // calls the use case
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

import '../domain/order.dart';
import 'order_providers.dart';

class OrderScreen extends ConsumerWidget {
  const OrderScreen({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final order = ref.watch(orderProvider(id));
    final refund = ref.watch(refundProvider(id));
    final cancel = ref.watch(cancelOrderProvider(id));
    final busy = order.isLoading || cancel.isLoading;

    return Scaffold(
      body: SafeArea(
        child: switch (order) {
          AsyncValue(:final value?) => Column(
              children: [
                Text('Order #$id: ${value.status.name}'),
                if (refund != null) Text('Refund: $refund'), // Money formats itself
                FilledButton(
                  onPressed: refund != null && !busy
                      ? () => ref.read(cancelOrderProvider(id).notifier).run(value, refund)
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

### `lib/main.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'features/orders/presentation/order_screen.dart';

void main() {
  runApp(                                  // ProviderScope is like QueryClientProvider
    const ProviderScope(child: MaterialApp(home: OrderScreen(id: 1))),
  );
}
```
