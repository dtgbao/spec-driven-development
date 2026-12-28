# Flutter: shared files

Flutter's official guide recommends MVVM with `ChangeNotifier`. `riverpod.md` and `bloc.md` show the two popular community choices. They replace only the ViewModel:

```text
Screen -> Riverpod provider | BLoC -> Repository -> API
                  |
                  v
            domain (rules)
```

`ddd.md` adds DDD. DDD models the rules, and Riverpod or BLoC manages the state. Thus DDD goes with one of them and does not replace it.

All three use feature folders: `features/orders/` contains all the code for orders. With MVVM, each feature has `data/`, `domain/` and `presentation/`. In real Flutter projects, a `features/` folder is more common than a `ui/` folder.

- **More than one feature uses a model:** put it in `lib/common/` or `lib/core/`.
- **Other layout:** Flutter's official sample app sorts by type. It has `lib/data/`, `lib/domain/` and `lib/ui/order/`. It is a good choice for a small app.

A widget is like a React component.

## Code

Riverpod and BLoC both use these files in `data/` and `domain/`, and the test. The rule is in `cancel_quote.dart`. DDD does not use them.

`Equatable` compares two objects by their values, not by reference. The package name in the test is `orders`.

### `lib/features/orders/domain/order.dart`

```dart
import 'package:equatable/equatable.dart';

enum OrderStatus { paid, shipped, cancelled }

class Order extends Equatable {            // immutable, compared by value
  const Order({
    required this.id,
    required this.status,
    required this.totalCents,
    required this.placedAt,
  });

  factory Order.fromJson(Map<String, dynamic> json) => Order(
        id: json['id'] as int,
        status: OrderStatus.values.byName(json['status'] as String),
        totalCents: json['totalCents'] as int,
        placedAt: DateTime.parse(json['placedAt'] as String),
      );

  final int id;
  final OrderStatus status;
  final int totalCents;
  final DateTime placedAt;

  Order copyWith({OrderStatus? status}) => Order(
        id: id,
        status: status ?? this.status,
        totalCents: totalCents,
        placedAt: placedAt,
      );

  @override
  List<Object?> get props => [id, status, totalCents, placedAt];
}
```

### `lib/features/orders/domain/cancel_quote.dart`

```dart
import 'package:equatable/equatable.dart';

import 'order.dart';

class CancelQuote extends Equatable {
  const CancelQuote({required this.allowed, required this.refundCents});

  final bool allowed;
  final int refundCents;

  @override
  List<Object?> get props => [allowed, refundCents];
}

// Pure code: no Flutter, no HTTP. `now` is an input, so a test can use any time.
CancelQuote quoteCancel(Order order, DateTime now) {
  if (order.status != OrderStatus.paid) {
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

class OrderApi {                           // service: HTTP only, no state
  OrderApi(this._client);

  final http.Client _client;

  Future<http.Response> getOrder(int id) => _client.get(Uri.https(_host, '/orders/$id'));

  Future<http.Response> cancelOrder(int id) =>
      _client.post(Uri.https(_host, '/orders/$id/cancel'));
}
```

### `lib/features/orders/data/order_repository.dart`

```dart
import '../domain/order.dart';

class OrderAlreadyShippedException implements Exception {}

abstract class OrderRepository {           // like a TypeScript interface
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

class OrderRepositoryImpl implements OrderRepository {
  OrderRepositoryImpl(this._api);

  final OrderApi _api;

  @override
  Future<Order> getOrder(int id) async {
    final response = _check(await _api.getOrder(id));
    return Order.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  @override
  Future<void> cancelOrder(int id) async => _check(await _api.cancelOrder(id));

  http.Response _check(http.Response response) => switch (response.statusCode) {
        >= 200 && < 300 => response,
        409 => throw OrderAlreadyShippedException(),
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
  final order =
      Order(id: 1, status: OrderStatus.paid, totalCents: 5000, placedAt: placedAt);

  test('refunds 100% for 24 hours, then 90%', () {
    final day = placedAt.add(const Duration(hours: 24));
    expect(quoteCancel(order, day).refundCents, 5000);
    expect(quoteCancel(order, day.add(const Duration(seconds: 1))).refundCents, 4500);
  });
}
```
