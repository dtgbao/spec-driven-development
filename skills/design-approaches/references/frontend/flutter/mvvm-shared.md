# Flutter with MVVM: shared files

`mvvm-riverpod.md` and `mvvm-bloc.md` use the architecture of the official Flutter guide. The guide uses `ChangeNotifier`, commands and `provider`. It names Riverpod and BLoC as other good choices. Only the view model and the dependency injection are different.

```text
UI layer        View  <---- UI state -----  View model      one view has one view model
                  |                             ^  |
                  +------- user event ----------|->|
                                                |  v
Domain layer                 models, and use cases if necessary
                                                ^  |
                                                |  v
Data layer                                 Repository       the only source of its data
                                                ^  |
                                                |  v
                                             Service        HTTP, database or platform
```

**`ui/` is by feature, and `data/` is by type.** A view and its view model are for one feature. Many features can use the same repository, so it is in no feature.

| Part | Folder | What it does | Knows |
|---|---|---|---|
| View | `ui/<feature>/widgets/` | Shows the state, and sends the events. It has no logic for data | Only its view model |
| View model | `ui/<feature>/view_models/` | Changes the data into the UI state, and has one command for each event | Repositories and use cases, as private fields |
| Model | `domain/models/` | Is immutable data, with only what the app needs | Nothing |
| Use case | `domain/use_cases/` | Holds logic that is too much for a view model. It is optional | Repositories |
| Repository | `data/repositories/<type>/` | Is the one source of its data. It has the cache, the new attempts and the error handling | Services, as private fields |
| Service | `data/services/` | Wraps one data source, and keeps no state | Nothing of the app |
| API model | `data/services/api/model/` | Has the form of the JSON | Nothing |

- **One source of truth:** only a repository changes its data. A view model asks for the change, and shows the answer.
- **One direction:** state goes from the data to the view, and events go from the view to the data.
- **Repositories do not know each other.** A view model or a use case puts the data of two repositories together.
- **Add a use case** only if one of these is true: it needs more than one repository, it is very complex, or more than one view model uses it.
- **State for the full app,** such as the session, is in a repository. It gives a `Stream`, and each view model reads it.
- **`Result`:** a service and a repository return a value or an error. They do not throw, so the view model cannot forget the error.
- **Offline first:** the repository reads the local service first, and then the API. The view model does not change.
- **Optimistic state:** the view model shows the new state before the answer, and goes back if the request fails. Do not use it for money.
- **Tests:** a view model needs only a fake repository, and a repository needs only a fake service. The fakes are in `testing/`.

## Code

Both files use this code. The syntax is Dart 3.13: a primary constructor, such as `class ApiClient(final http.Client _client)`, also declares the fields. The refund rule is in `order.dart`. The package name is `orders`.

### `lib/utils/result.dart`

```dart
sealed class const Result<T>() {
  const factory ok(T value) = Ok._;
  const factory error(Exception error) = Error._;
}

final class const Ok<T>._(final T value) extends Result<T>;

final class const Error<T>._(final Exception error) extends Result<T>;
```

### `lib/domain/models/order/order.dart`

```dart
import 'package:equatable/equatable.dart';

enum OrderStatus { paid, shipped, cancelled }

class const Order({
  required final int id,
  required final OrderStatus status,
  required final int totalCents,
  required final DateTime placedAt,
}) extends Equatable {
  // The rule. It is null when the user cannot cancel.
  int? refundCentsAt(DateTime now) {
    if (status != .paid) return null;
    final isNew = now.difference(placedAt) <= const Duration(hours: 24);
    return totalCents * (isNew ? 100 : 90) ~/ 100;
  }

  Order copyWith({OrderStatus? status}) =>
      Order(id: id, status: status ?? this.status, totalCents: totalCents, placedAt: placedAt);

  @override
  List<Object?> get props => [id, status, totalCents, placedAt];
}
```

### `lib/domain/models/order/order_exception.dart`

```dart
sealed class const OrderException() implements Exception; // the problems that the app expects

final class const OrderNotFoundException() extends OrderException;

final class const OrderNotCancellableException() extends OrderException;

final class const RefundChangedException() extends OrderException;
```

### `lib/data/services/api/model/order/order_api_model.dart`

```dart
class const OrderApiModel({
  required final int id,
  required final String status,
  required final int totalCents,
  required final DateTime placedAt,
}) {
  // The pattern checks the names and the types.
  factory fromJson(Object? json) => switch (json) {
    {
      'id': final int id,
      'status': final String status,
      'totalCents': final int totalCents,
      'placedAt': final String placedAt,
    } =>
      OrderApiModel(
        id: id,
        status: status,
        totalCents: totalCents,
        placedAt: DateTime.parse(placedAt),
      ),
    _ => throw const FormatException('The order has a wrong form.'),
  };
}
```

### `lib/data/services/api/api_client.dart`

```dart
import 'dart:convert';
import 'dart:developer';

import 'package:http/http.dart' as http;

import '../../../utils/result.dart';
import 'model/order/order_api_model.dart';

// flutter run --dart-define=API_HOST=...
const _host = String.fromEnvironment('API_HOST', defaultValue: 'api.example.com');

class const ApiException(final int statusCode) implements Exception;

// A service: it calls the API, and keeps no state.
class ApiClient(final http.Client _client) {
  Future<Result<OrderApiModel>> getOrder(int id) => _send(
    () => _client.get(Uri.https(_host, '/orders/$id')),
    (body) => .fromJson(jsonDecode(body)),
  );

  Future<Result<void>> cancelOrder(int id) =>
      _send(() => _client.post(Uri.https(_host, '/orders/$id/cancel')), (_) {});

  void close() => _client.close();

  // The only `try` of the app for HTTP: an exception becomes a `Result`.
  Future<Result<T>> _send<T>(
    Future<http.Response> Function() request,
    T Function(String body) read,
  ) async {
    try {
      final response = await request();
      return switch (response.statusCode) {
        >= 200 && < 300 => .ok(read(response.body)),
        final code => .error(ApiException(code)),
      };
    } on Exception catch (error, stackTrace) {
      // no network, or JSON with a wrong form
      log('The request failed', error: error, stackTrace: stackTrace);
      return .error(error);
    }
  }
}
```

### `lib/data/repositories/order/order_repository.dart`

```dart
import '../../../domain/models/order/order.dart';
import '../../../utils/result.dart';

// A second class, such as `OrderRepositoryLocal`, can give data for development.
abstract interface class OrderRepository {
  Future<Result<Order>> getOrder(int id);

  /// Gives the cancelled order.
  Future<Result<Order>> cancelOrder(Order order);
}
```

### `lib/data/repositories/order/order_repository_remote.dart`

```dart
import '../../../domain/models/order/order.dart';
import '../../../domain/models/order/order_exception.dart';
import '../../../utils/result.dart';
import '../../services/api/api_client.dart';
import '../../services/api/model/order/order_api_model.dart';
import 'order_repository.dart';

class OrderRepositoryRemote(final ApiClient _apiClient) implements OrderRepository {
  @override
  Future<Result<Order>> getOrder(int id) async => switch (await _apiClient.getOrder(id)) {
    Ok(:final value) => _toOrder(value),
    Error(:final error) => .error(_toException(error)),
  };

  @override
  Future<Result<Order>> cancelOrder(Order order) async =>
      switch (await _apiClient.cancelOrder(order.id)) {
        Ok() => .ok(order.copyWith(status: .cancelled)),
        Error(:final error) => .error(_toException(error)),
      };

  // API model -> domain model.
  Result<Order> _toOrder(OrderApiModel model) => switch (OrderStatus.values
      .asNameMap()[model.status]) {
    final status? => .ok(
      Order(id: model.id, status: status, totalCents: model.totalCents, placedAt: model.placedAt),
    ),
    null => .error(FormatException('Unknown order status', model.status)),
  };

  // Only the data layer knows HTTP codes.
  Exception _toException(Exception error) => switch (error) {
    ApiException(statusCode: 404) => const OrderNotFoundException(),
    ApiException(statusCode: 409) => const OrderNotCancellableException(),
    _ => error,
  };
}
```

### `lib/routing/routes.dart`

```dart
abstract final class Routes {
  static const order = r'/orders/:id(\d+)'; // another text is not a page
  static String orderWithId(int id) => '/orders/$id';
}
```

### `lib/ui/order/widgets/order_error_message.dart`

```dart
import '../../../domain/models/order/order_exception.dart';

extension OrderErrorMessage on Exception {
  String get message => switch (this) {
    OrderNotFoundException() => 'This order does not exist.',
    OrderNotCancellableException() => 'You cannot cancel this order.',
    RefundChangedException() => 'The refund changed. Check the new amount.',
    _ => 'Try again.',
  };
}
```

### `testing/fakes/repositories/fake_order_repository.dart`

```dart
import 'package:orders/data/repositories/order/order_repository.dart';
import 'package:orders/domain/models/order/order.dart';
import 'package:orders/utils/result.dart';

class FakeOrderRepository(final Order _order) implements OrderRepository {
  int cancelCalls = 0;

  @override
  Future<Result<Order>> getOrder(int id) async => .ok(_order);

  @override
  Future<Result<Order>> cancelOrder(Order order) async {
    cancelCalls++;
    return .ok(order.copyWith(status: .cancelled));
  }
}
```

### `test/data/repositories/order/order_repository_remote_test.dart`

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:orders/data/repositories/order/order_repository_remote.dart';
import 'package:orders/data/services/api/api_client.dart';
import 'package:orders/domain/models/order/order.dart';
import 'package:orders/domain/models/order/order_exception.dart';
import 'package:orders/utils/result.dart';

void main() {
  test('changes the code 409 into an error of the domain', () async {
    final client = MockClient((_) async => http.Response('', 409));
    final repository = OrderRepositoryRemote(ApiClient(client));
    final order = Order(id: 1, status: .shipped, totalCents: 5000, placedAt: .utc(2026));

    final result = await repository.cancelOrder(order);

    expect(
      result,
      isA<Error<Order>>().having((e) => e.error, 'error', isA<OrderNotCancellableException>()),
    );
  });
}
```

### `test/domain/models/order/order_test.dart`

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:orders/domain/models/order/order.dart';

void main() {
  test('refunds 100% for 24 hours, then 90%', () {
    final placedAt = DateTime.utc(2026, 12, 27, 8);
    final day = placedAt.add(const Duration(hours: 24));
    final order = Order(id: 1, status: .paid, totalCents: 5000, placedAt: placedAt);

    expect(order.refundCentsAt(day), 5000);
    expect(order.refundCentsAt(day.add(const Duration(seconds: 1))), 4500);
  });
}
```
