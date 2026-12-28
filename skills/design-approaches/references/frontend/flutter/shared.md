# Flutter: shared files

`riverpod.md` and `bloc.md` keep all the code of a feature in one folder. This is the most common layout of the community.

```text
Screen -> Riverpod provider | BLoC -> Repository -> API
                  |
                  v
            domain (rules)
```

`riverpod.md` and `bloc.md` use feature folders: `features/orders/` contains all the code for orders. Each feature has `data/`, `domain/` and `presentation/`. In real Flutter projects, a `features/` folder is more common than a `ui/` folder.

- **More than one feature uses a model:** put it in `lib/common/` or `lib/core/`.
- **Other layouts:** `mvvm-shared.md` has the layers of the official Flutter guide, and `ddd-shared.md` has the layers of DDD.

A widget is like a React component.

## Code

`riverpod.md` and `bloc.md` use these files in `data/` and `domain/`, and the test. The rule is in `cancel_quote.dart`.

`Equatable` compares two objects by their values, not by reference. The syntax is Dart 3.13: a primary constructor, such as `class OrderApi(final http.Client _client)`, also declares the fields. The package name in the test is `orders`.

### `lib/features/orders/domain/order.dart`

```dart
import 'package:equatable/equatable.dart';

enum OrderStatus { paid, shipped, cancelled }

// Immutable, compared by value.
class const Order({
  required final int id,
  required final OrderStatus status,
  required final int totalCents,
  required final DateTime placedAt,
}) extends Equatable {
  // The pattern checks the names and the types.
  factory fromJson(Map<String, dynamic> json) => switch (json) {
    {
      'id': final int id,
      'status': final String status,
      'totalCents': final int totalCents,
      'placedAt': final String placedAt,
    } =>
      Order(
        id: id,
        status:
            OrderStatus.values.asNameMap()[status] ??
            (throw FormatException('Unknown order status', status)),
        totalCents: totalCents,
        placedAt: .parse(placedAt),
      ),
    _ => throw const FormatException('The order has a wrong form.'),
  };

  Order copyWith({OrderStatus? status}) =>
      Order(id: id, status: status ?? this.status, totalCents: totalCents, placedAt: placedAt);

  @override
  List<Object?> get props => [id, status, totalCents, placedAt];
}
```

### `lib/features/orders/domain/cancel_quote.dart`

```dart
import 'package:equatable/equatable.dart';

import 'order.dart';

class const CancelQuote({required final bool allowed, required final int refundCents})
    extends Equatable {
  @override
  List<Object?> get props => [allowed, refundCents];
}

// Pure code: no Flutter, no HTTP. `now` is an input, so a test can use any time.
CancelQuote quoteCancel(Order order, DateTime now) {
  if (order.status != .paid) {
    return const CancelQuote(allowed: false, refundCents: 0);
  }
  final percent = now.difference(order.placedAt) <= const Duration(hours: 24) ? 100 : 90;
  return CancelQuote(allowed: true, refundCents: order.totalCents * percent ~/ 100);
}
```

### `lib/features/orders/data/order_api.dart`

```dart
import 'package:http/http.dart' as http;

// flutter run --dart-define=API_HOST=...
const _host = String.fromEnvironment('API_HOST', defaultValue: 'api.example.com');

// Service: HTTP only, no state.
class OrderApi(final http.Client _client) {
  Future<http.Response> getOrder(int id) => _client.get(Uri.https(_host, '/orders/$id'));

  Future<http.Response> cancelOrder(int id) => _client.post(Uri.https(_host, '/orders/$id/cancel'));
}
```

### `lib/features/orders/data/order_repository.dart`

```dart
import '../domain/order.dart';

class const OrderAlreadyShippedException() implements Exception;

// Like a TypeScript interface.
abstract interface class OrderRepository {
  Future<Order> getOrder(int id);
  Future<void> cancelOrder(int id);
}
```

### `lib/features/orders/data/order_repository_impl.dart`

```dart
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../domain/order.dart';
import 'order_api.dart';
import 'order_repository.dart';

class OrderRepositoryImpl(final OrderApi _api) implements OrderRepository {
  @override
  Future<Order> getOrder(int id) async {
    final response = _check(await _api.getOrder(id));
    return Order.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  @override
  Future<void> cancelOrder(int id) async => _check(await _api.cancelOrder(id));

  http.Response _check(http.Response response) => switch (response.statusCode) {
    >= 200 && < 300 => response,
    409 => throw const OrderAlreadyShippedException(),
    final code => throw http.ClientException('HTTP $code'),
  };
}
```

### `test/features/orders/domain/cancel_quote_test.dart`

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:orders/features/orders/domain/cancel_quote.dart';
import 'package:orders/features/orders/domain/order.dart';

void main() {
  final placedAt = DateTime.utc(2026, 12, 27, 8);
  final order = Order(id: 1, status: .paid, totalCents: 5000, placedAt: placedAt);

  test('refunds 100% for 24 hours, then 90%', () {
    final day = placedAt.add(const Duration(hours: 24));
    expect(quoteCancel(order, day).refundCents, 5000);
    expect(quoteCancel(order, day.add(const Duration(seconds: 1))).refundCents, 4500);
  });
}
```
