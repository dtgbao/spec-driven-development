# DDD with Riverpod

In MVVM, the rule is a function next to the order. In DDD, the rule is **in** the order. Code calls `order.cancel()`, and the order refuses a wrong change.

The view model has only the state of the screen. Each action of the user is one use case in `application/`. `ddd-shared.md` explains the layers.

## When to use

- The app owns many rules or many forms, such as an offline app, a point of sale or a booking app.
- The team already uses Riverpod, or wants little code for the state.
- Do not use it when the server owns the rules and the app mostly shows data. Use MVVM.

## Flow

```text
presentation     OrderPage -- cancel() --> OrderViewModel
                     ^                      |        |
                     +----- OrderView ------+        | raw id
                                                     v
application                              GetOrder, CancelOrder
                                             |            |
                                             v            v
domain           OrderRepository (interface)    OrderId, Order.cancel (rules)
                         ^
                         |  Order or OrderFailure
infrastructure   OrderRepositoryImpl
                         ^
                         |  OrderDto or an exception
                 OrderRemoteDataSource -> HTTP API (rules again)
```

## Folder hierarchy

```text
lib/
├── presentation/
│   ├── core/
│   │   └── app.dart                           # MaterialApp
│   ├── orders/
│   │   ├── order_failure_message.dart         # in `ddd-shared.md`
│   │   ├── order_page.dart                    # screen
│   │   └── order_view_model.dart              # state of the screen
│   └── routes/
│       └── router.dart                        # routes
├── application/
│   └── orders/
│       ├── cancel_order.dart                  # use case
│       └── get_order.dart                     # use case
├── domain/                                    # in `ddd-shared.md`
│   ├── core/                                  # for all features
│   │   ├── money.dart                         # value object
│   │   └── result.dart                        # a value or a failure
│   └── orders/
│       ├── order.dart                         # entity, rules
│       ├── order_failure.dart                 # expected problems
│       ├── order_id.dart                      # value object
│       └── order_repository.dart              # interface
├── infrastructure/                            # in `ddd-shared.md`
│   ├── core/
│   │   └── api_exception.dart                 # HTTP code
│   └── orders/
│       ├── order_dto.dart                     # JSON -> entity
│       ├── order_remote_data_source.dart      # HTTP
│       └── order_repository_impl.dart         # exception -> failure
├── injection.dart                             # dependency injection
└── main.dart                                  # starts the app
test/
├── application/orders/cancel_order_test.dart  # test of the steps
└── domain/orders/order_test.dart              # in `ddd-shared.md`
```

**Also add, if the app needs them:** `presentation/core/` for the theme and the shared widgets, and `order_local_data_source.dart` for a cache.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `domain/<feature>/` | The entities, the value objects, the failures and the interfaces | `domain/` only. No Flutter, no HTTP |
| `application/<feature>/` | The use cases: the steps, but no rules | `domain/` |
| `infrastructure/<feature>/` | The repositories, the data sources and the DTOs | `domain/` |
| `presentation/<feature>/` | The widgets and the view models | `application/`, `domain/`, and the providers of `injection.dart` |
| `<layer>/core/` | What the features of this layer share | The same as its layer |
| `injection.dart` | The providers of the repositories and the use cases | All layers but `presentation/` |

## Good and Bad

- **Good:** all the rules of an order are in one class, and you can test them without Flutter or HTTP. The app cannot forget a failure.
- **Bad:** many files for one action. A new feature adds a folder in each layer.

## Code

Use case: cancel an order, and show the refund first. The files of `domain/` and `infrastructure/`, the texts of the failures and the test of the rules are in `ddd-shared.md`.

### `lib/application/orders/get_order.dart`

```dart
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_id.dart';
import 'package:orders/domain/orders/order_repository.dart';

class GetOrder(final OrderRepository _orderRepository) {
  Future<Result<Order, OrderFailure>> call(String rawId) async => switch (OrderId.parse(rawId)) {
    // raw data -> value object
    Ok(value: final id) => await _orderRepository.getOrder(id),
    Err(:final failure) => Err(failure),
  };
}
```

### `lib/application/orders/cancel_order.dart`

```dart
import 'package:orders/domain/core/money.dart';
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_repository.dart';

// The steps, but no rules.
class CancelOrder(
  final OrderRepository _orderRepository, {
  final DateTime Function() _now = DateTime.now, // a caller writes `now:`
}) {
  Future<Result<Order, OrderFailure>> call(Order order, {required Money shownRefund}) async =>
      switch (order.cancel(shownRefund: shownRefund, now: _now())) {
        // 1. the entity checks
        Ok(value: final cancelled) => await _orderRepository.cancelOrder(
          cancelled,
        ), // 2. the server decides
        Err(:final failure) => Err(failure),
      };
}
```

### `lib/injection.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import 'package:orders/application/orders/cancel_order.dart';
import 'package:orders/application/orders/get_order.dart';
import 'package:orders/domain/orders/order_repository.dart';
import 'package:orders/infrastructure/orders/order_remote_data_source.dart';
import 'package:orders/infrastructure/orders/order_repository_impl.dart';

// Only this file knows the implementation. A test replaces this provider.
final orderRepositoryProvider = Provider<OrderRepository>((ref) {
  final client = http.Client();
  ref.onDispose(client.close);
  return OrderRepositoryImpl(OrderRemoteDataSource(client));
});

final getOrderProvider = Provider((ref) => GetOrder(ref.watch(orderRepositoryProvider)));

final cancelOrderProvider = Provider((ref) => CancelOrder(ref.watch(orderRepositoryProvider)));
```

### `lib/presentation/orders/order_view_model.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:orders/domain/core/money.dart';
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/injection.dart';

// What the screen shows. `failure` is the result of the last cancel.
typedef OrderView = ({Order order, Money? refund, OrderFailure? failure});

final orderViewModelProvider = AsyncNotifierProvider.autoDispose
    .family<OrderViewModel, Result<OrderView, OrderFailure>, String>(OrderViewModel.new);

class OrderViewModel(final String rawId) // the text from the link
    extends AsyncNotifier<Result<OrderView, OrderFailure>> {
  @override
  Future<Result<OrderView, OrderFailure>> build() async =>
      switch (await ref.watch(getOrderProvider)(rawId)) {
        Ok(value: final order) => Ok(_view(order)),
        Err(:final failure) => Err(failure),
      };

  Future<void> cancel() async {
    final shown = state.value;
    if (state.isLoading || shown is! Ok<OrderView, OrderFailure>) return; // double tap
    final (:order, :refund, failure: _) = shown.value;
    if (refund == null) return;
    final getOrder = ref.read(getOrderProvider);
    final cancelOrder = ref.read(cancelOrderProvider);

    state = const AsyncLoading(); // the screen keeps the old value
    final view = switch (await cancelOrder(order, shownRefund: refund)) {
      Ok(value: final cancelled) => _view(cancelled),
      Err(:final failure) => switch (await getOrder(rawId)) {
        // the order can be shipped now
        Ok(value: final latest) => _view(latest, failure),
        Err() => _view(order, failure),
      },
    };
    if (!ref.mounted) return; // the user closed the screen
    state = AsyncData(Ok(view));
  }

  OrderView _view(Order order, [OrderFailure? failure]) =>
      (order: order, refund: order.refundAt(DateTime.now()), failure: failure);
}
```

### `lib/presentation/orders/order_page.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'package:orders/domain/core/result.dart';
import 'package:orders/presentation/orders/order_failure_message.dart';
import 'package:orders/presentation/orders/order_view_model.dart';

// Shows the state, and knows no rule.
class const OrderPage({super.key, required final String rawId}) extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(orderViewModelProvider(rawId));
    return Scaffold(
      body: SafeArea(
        child: switch (state.value) {
          null => const CircularProgressIndicator(), // a failure is a value, so no `AsyncError`
          Err(:final failure) => Text(failure.message),
          Ok(value: (:final order, :final refund, :final failure)) => Column(
            children: [
              Text('Order #${order.id}: ${order.status.name}'),
              if (refund != null) Text('Refund: $refund'), // Money formats itself
              FilledButton(
                onPressed: refund != null && !state.isLoading
                    ? () => ref.read(orderViewModelProvider(rawId).notifier).cancel()
                    : null,
                child: const Text('Cancel order'),
              ),
              if (failure != null && !state.isLoading) Text(failure.message),
            ],
          ),
        },
      ),
    );
  }
}
```

### `lib/presentation/routes/router.dart`

```dart
import 'package:go_router/go_router.dart';

import 'package:orders/presentation/orders/order_page.dart';

final router = GoRouter(
  initialLocation: '/orders/1',
  routes: [
    GoRoute(
      // the id stays raw: the domain checks it
      path: '/orders/:id',
      builder: (context, state) => OrderPage(rawId: state.pathParameters['id']!),
    ),
  ],
);
```

### `lib/presentation/core/app.dart`

```dart
import 'package:material_ui/material_ui.dart';

import 'package:orders/presentation/routes/router.dart';

class const App({super.key}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => MaterialApp.router(routerConfig: router);
}
```

### `lib/main.dart`

```dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'package:orders/presentation/core/app.dart';

void main() => runApp(const ProviderScope(child: App()));
```

### `test/application/orders/cancel_order_test.dart`

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:orders/application/orders/cancel_order.dart';
import 'package:orders/domain/core/money.dart';
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_id.dart';
import 'package:orders/domain/orders/order_repository.dart';

class MockOrderRepository extends Mock implements OrderRepository {}

void main() {
  test('does not call the server when the refund changed', () async {
    final placedAt = DateTime.utc(2026, 12, 27, 8);
    final order = Order(id: OrderId(1), status: .paid, total: Money(5000), placedAt: placedAt);
    final repository = MockOrderRepository();
    final cancelOrder = CancelOrder(
      repository,
      now: () => placedAt.add(const Duration(hours: 25)), // the refund is now 90%
    );

    final result = await cancelOrder(order, shownRefund: Money(5000)); // the user saw 100%

    expect(
      result,
      isA<Err<Order, OrderFailure>>().having((err) => err.failure, 'failure', isA<RefundChanged>()),
    );
    verifyZeroInteractions(repository);
  });
}
```
