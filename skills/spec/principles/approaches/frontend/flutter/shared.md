# Flutter: shared files

Flutter's official guide recommends MVVM with `ChangeNotifier`. `riverpod.md` and `bloc.md` show the two popular community choices. They replace only the ViewModel:

```text
Screen -> Riverpod provider | BLoC -> Repository -> API
                  |
                  v
            domain (rules)
```

`ddd.md` adds DDD. DDD models the rules, and Riverpod or BLoC manages the state. Thus DDD goes with one of them and does not replace it.

The folder names of MVVM follow Flutter's official sample app, which has `data`, `domain` and `ui`.

A widget is like a React component.

## Code

Riverpod and BLoC both use these four files. The rule is in `cancel_quote.dart`. DDD does not use them.

### `lib/domain/order.dart`

```dart
enum OrderStatus { paid, shipped, cancelled }

class Order {                              // immutable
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

  Order withStatus(OrderStatus status) =>
      Order(id: id, status: status, totalCents: totalCents, placedAt: placedAt);
}
```

### `lib/domain/cancel_quote.dart`

```dart
import 'order.dart';

class CancelQuote {
  const CancelQuote({required this.allowed, required this.refundCents});

  final bool allowed;
  final int refundCents;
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

### `lib/data/services/order_api.dart`

```dart
import 'package:http/http.dart' as http;

class OrderApi {                           // service: HTTP only, no state
  OrderApi(this._client, this._host);

  final http.Client _client;
  final String _host;

  Future<http.Response> get(int id) => _client.get(Uri.https(_host, '/orders/$id'));

  Future<http.Response> cancel(int id) =>
      _client.post(Uri.https(_host, '/orders/$id/cancel'));
}
```

### `lib/data/repositories/order_repository.dart`

```dart
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../../domain/order.dart';
import '../services/order_api.dart';

class OrderAlreadyShipped implements Exception {}

abstract interface class OrderRepository { // like a TypeScript interface
  Future<Order> get(int id);
  Future<void> cancel(int id);
}

class ApiOrderRepository implements OrderRepository {
  ApiOrderRepository(this._api);

  final OrderApi _api;

  @override
  Future<Order> get(int id) async {
    final response = _check(await _api.get(id));
    return Order.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  @override
  Future<void> cancel(int id) async => _check(await _api.cancel(id));

  http.Response _check(http.Response response) => switch (response.statusCode) {
        >= 200 && < 300 => response,
        409 => throw OrderAlreadyShipped(),
        final code => throw http.ClientException('HTTP $code'),
      };
}
```
