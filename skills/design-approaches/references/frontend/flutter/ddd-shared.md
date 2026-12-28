# Flutter with DDD: shared files

`ddd-riverpod.md` and `ddd-bloc.md` use the same four layers. DDD models the rules, and Riverpod or BLoC manages the state. Thus only `application/` and `presentation/` are different.

```text
presentation     the widgets                    raw data goes down, state comes up
     |
application      what to do next                no rule, no widget, no HTTP
     |
domain           entities, value objects,       pure Dart, imports no other layer
     ^           failures, interfaces
     |
infrastructure   repositories, data sources,    JSON and exceptions stop here
                 DTOs
```

**The layers hold the features.** Each layer has a folder for each feature, and `core/` for what its features share. A feature does not need all layers: a splash screen is only in `presentation/`. MVVM does the opposite, because its features hold the layers.

| Part | Layer | What it does |
|---|---|---|
| Entity | `domain/` | Has an id, and holds its own rules. `order.cancel()` refuses a wrong change |
| Value object | `domain/` | Has no id. It checks a raw value one time, so a wrong value cannot go further |
| Failure | `domain/` | Is one of the expected problems. It is a value that a method returns, not an exception |
| Repository interface | `domain/` | Says what the app needs, in the words of the domain |
| Repository | `infrastructure/` | Changes a DTO into an entity, and an exception into a failure. It also decides about a cache |
| Data source | `infrastructure/` | Calls one API, one database or one sensor. It gives DTOs, and it can throw |
| DTO | `infrastructure/` | Has the form of the JSON or of the table row |

- **Raw data:** a widget sends what the user typed, as a `String`. `application/` makes the value object. This is also true for a form: the widget only shows the failure.
- **One `try`:** only a repository catches an exception. `Result` makes the caller handle both cases, because Dart checks each `switch` on a `sealed` class.
- **The server still owns the rules** if there is a server. The app must also handle its answer.
- **Between features:** one feature can use another one, but only in the direction of its layers.
- **To delete a feature,** delete its folder in each layer.
- **A client library that already gives typed data** needs no data source. The repository calls it.
- **Next to MVVM features:** do not mix the two layouts in one app, because both use the folder names `domain/` and `presentation/`.

## Code

Both files use this code. The syntax is Dart 3.13: a primary constructor, such as `class Money(final int cents)`, also declares the fields. The code has the rule in `order.dart`, and the test of the rule. The package name is `orders`.

### `lib/domain/core/result.dart`

```dart
sealed class const Result<T, F>(); // a value or a failure, never the two

final class const Ok<T, F>(final T value) extends Result<T, F>;

final class const Err<T, F>(final F failure) extends Result<T, F>;
```

### `lib/domain/core/money.dart`

```dart
import 'package:equatable/equatable.dart';

// Value object: no id, only a value.
class Money(final int cents) extends Equatable {
  this {
    if (cents < 0) throw ArgumentError.value(cents, 'cents'); // never a wrong value
  }

  Money percent(int value) => Money(cents * value ~/ 100);

  @override // two objects with the same cents are equal
  List<Object?> get props => [cents];

  @override
  String toString() => '\$${(cents / 100).toStringAsFixed(2)}';
}
```

### `lib/domain/orders/order_failure.dart`

```dart
sealed class const OrderFailure(); // each problem that the app expects

final class const OrderNotFound() extends OrderFailure;

final class const OrderCannotBeCancelled() extends OrderFailure;

final class const RefundChanged() extends OrderFailure;

final class const OrderUnavailable() extends OrderFailure; // no network, or a server error
```

### `lib/domain/orders/order_id.dart`

```dart
import 'package:equatable/equatable.dart';

import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order_failure.dart';

// Value object: the check is in one place.
class OrderId(final int value) extends Equatable {
  this {
    if (value < 1) throw ArgumentError.value(value, 'value'); // never a wrong value
  }

  // For raw text, such as a part of a link: a wrong text is a failure, not a crash.
  static Result<OrderId, OrderFailure> parse(String raw) {
    final value = int.tryParse(raw);
    return value == null || value < 1 ? const Err(OrderNotFound()) : Ok(OrderId(value));
  }

  @override
  List<Object?> get props => [value];

  @override
  String toString() => '$value';
}
```

### `lib/domain/orders/order.dart`

```dart
import 'package:equatable/equatable.dart';

import 'package:orders/domain/core/money.dart';
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_id.dart';

enum OrderStatus { paid, shipped, cancelled }

// Entity: it has an id and its own rules.
class const Order({
  required final OrderId id,
  required final OrderStatus status,
  required final Money total,
  required final DateTime placedAt,
}) extends Equatable {
  // It is null when the user cannot cancel.
  Money? refundAt(DateTime now) {
    if (status != .paid) return null;
    final isNew = now.difference(placedAt) <= const Duration(hours: 24);
    return total.percent(isNew ? 100 : 90);
  }

  // All the rules are here. No other layer repeats them.
  Result<Order, OrderFailure> cancel({required Money shownRefund, required DateTime now}) {
    final refund = refundAt(now);
    if (refund == null) return const Err(OrderCannotBeCancelled());
    if (refund != shownRefund) return const Err(RefundChanged());
    return Ok(Order(id: id, status: .cancelled, total: total, placedAt: placedAt));
  }

  // All the fields: with only the id, the screen would not see a new status.
  @override
  List<Object?> get props => [id, status, total, placedAt];
}
```

### `lib/domain/orders/order_repository.dart`

```dart
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_id.dart';

// The domain says what it needs.
abstract interface class OrderRepository {
  Future<Result<Order, OrderFailure>> getOrder(OrderId id);

  /// Sends a cancelled order to the server, and gives it back if the server agrees.
  Future<Result<Order, OrderFailure>> cancelOrder(Order cancelled);
}
```

### `lib/infrastructure/core/api_exception.dart`

```dart
// Only `infrastructure/` knows HTTP codes.
class const ApiException(final int statusCode) implements Exception;
```

### `lib/infrastructure/orders/order_dto.dart`

```dart
import 'package:orders/domain/core/money.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_id.dart';

// The form of the JSON.
class const OrderDto({
  required final int id,
  required final String status,
  required final int totalCents,
  required final String placedAt,
}) {
  // The pattern checks the names and the types.
  factory fromJson(Map<String, dynamic> json) => switch (json) {
    {
      'id': final int id,
      'status': final String status,
      'totalCents': final int totalCents,
      'placedAt': final String placedAt,
    } =>
      OrderDto(id: id, status: status, totalCents: totalCents, placedAt: placedAt),
    _ => throw const FormatException('The order has a wrong form.'),
  };

  Order toDomain() => Order(
    id: OrderId(id),
    status: OrderStatus.values.byName(status),
    total: Money(totalCents),
    placedAt: DateTime.parse(placedAt),
  );
}
```

### `lib/infrastructure/orders/order_remote_data_source.dart`

```dart
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:orders/infrastructure/core/api_exception.dart';
import 'package:orders/infrastructure/orders/order_dto.dart';

// flutter run --dart-define=API_HOST=...
const _host = String.fromEnvironment('API_HOST', defaultValue: 'api.example.com');

// HTTP only: gives a DTO, or throws.
class OrderRemoteDataSource(final http.Client _client) {
  Future<OrderDto> getOrder(int id) async {
    final response = _check(await _client.get(Uri.https(_host, '/orders/$id')));
    return OrderDto.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  Future<void> cancelOrder(int id) async =>
      _check(await _client.post(Uri.https(_host, '/orders/$id/cancel')));

  http.Response _check(http.Response response) => switch (response.statusCode) {
    >= 200 && < 300 => response,
    final code => throw ApiException(code),
  };
}
```

### `lib/infrastructure/orders/order_repository_impl.dart`

```dart
import 'dart:developer';

import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_id.dart';
import 'package:orders/domain/orders/order_repository.dart';
import 'package:orders/infrastructure/core/api_exception.dart';
import 'package:orders/infrastructure/orders/order_remote_data_source.dart';

// A cache adds a local data source to the constructor.
class OrderRepositoryImpl(final OrderRemoteDataSource _remote) implements OrderRepository {
  @override
  Future<Result<Order, OrderFailure>> getOrder(OrderId id) =>
      _guard(() async => (await _remote.getOrder(id.value)).toDomain());

  @override
  Future<Result<Order, OrderFailure>> cancelOrder(Order cancelled) => _guard(() async {
    await _remote.cancelOrder(cancelled.id.value);
    return cancelled;
  });

  // The only `try` of the feature: an exception becomes a failure.
  Future<Result<Order, OrderFailure>> _guard(Future<Order> Function() request) async {
    try {
      return Ok(await request());
    } on ApiException catch (error) {
      return Err(switch (error.statusCode) {
        404 => const OrderNotFound(),
        409 => const OrderCannotBeCancelled(),
        _ => const OrderUnavailable(),
      });
    } catch (error, stackTrace) {
      // no network, or JSON with a wrong form
      log('Order request failed', error: error, stackTrace: stackTrace);
      return const Err(OrderUnavailable());
    }
  }
}
```

### `lib/presentation/orders/order_failure_message.dart`

```dart
import 'package:orders/domain/orders/order_failure.dart';

extension OrderFailureMessage on OrderFailure {
  String get message => switch (this) {
    // a new failure with no text does not compile
    OrderNotFound() => 'This order does not exist.',
    OrderCannotBeCancelled() => 'You cannot cancel this order.',
    RefundChanged() => 'The refund changed. Check the new amount.',
    OrderUnavailable() => 'Try again.',
  };
}
```

### `test/domain/orders/order_test.dart`

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:orders/domain/core/money.dart';
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_id.dart';

void main() {
  final placedAt = DateTime.utc(2026, 12, 27, 8);
  final order = Order(id: OrderId(1), status: .paid, total: Money(5000), placedAt: placedAt);
  final later = placedAt.add(const Duration(hours: 25));

  test('cancels when the user saw the correct refund', () {
    final result = order.cancel(shownRefund: Money(4500), now: later);
    expect(
      result,
      isA<Ok<Order, OrderFailure>>().having(
        (ok) => ok.value.status,
        'status',
        OrderStatus.cancelled,
      ),
    );
  });

  test('refuses an old refund', () {
    final result = order.cancel(shownRefund: Money(5000), now: later);
    expect(
      result,
      isA<Err<Order, OrderFailure>>().having((err) => err.failure, 'failure', isA<RefundChanged>()),
    );
  });
}
```
