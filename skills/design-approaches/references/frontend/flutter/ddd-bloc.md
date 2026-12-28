# DDD with BLoC

In MVVM, the rule is a function next to the order. In DDD, the rule is **in** the order. Code calls `order.cancel()`, and the order refuses a wrong change.

The BLoC is in `application/`, not in `presentation/`. It takes the place of the use cases: an event goes in, the BLoC decides what to do next, and a state comes out. `ddd-shared.md` explains the layers.

## When to use

- The app owns many rules or many forms, such as an offline app, a point of sale or a booking app.
- A large team needs one strict pattern, and you must know which event caused each state.
- Do not use it when the server owns the rules and the app mostly shows data. Use MVVM.

## Flow

```text
presentation     OrderPage -- OrderStarted(raw id), OrderCancelPressed -+
                     ^                                                  |
                     +---- OrderState ----+                             |
                                          |                             v
application                               +------------------------ OrderBloc
                                                                    |      |
                         +------------------------------------------+      |
                         v                                                 v
domain           OrderRepository (interface)        OrderId, Order.cancel (rules)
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
│   │   └── app.dart                       # MaterialApp
│   ├── orders/
│   │   ├── order_failure_message.dart     # in `ddd-shared.md`
│   │   └── order_page.dart                # screen
│   └── routes/
│       └── router.dart                    # routes
├── application/
│   ├── core/
│   │   └── app_bloc_observer.dart         # logs each state change
│   └── orders/
│       ├── order_bloc.dart                # the steps: event -> state
│       ├── order_event.dart               # what the user did
│       └── order_state.dart               # what the screen shows
├── domain/                                # in `ddd-shared.md`
│   ├── core/                              # for all features
│   │   ├── money.dart                     # value object
│   │   └── result.dart                    # a value or a failure
│   └── orders/
│       ├── order.dart                     # entity, rules
│       ├── order_failure.dart             # expected problems
│       ├── order_id.dart                  # value object
│       └── order_repository.dart          # interface
├── infrastructure/                        # in `ddd-shared.md`
│   ├── core/
│   │   └── api_exception.dart             # HTTP code
│   └── orders/
│       ├── order_dto.dart                 # JSON -> entity
│       ├── order_remote_data_source.dart  # HTTP
│       └── order_repository_impl.dart     # exception -> failure
└── main.dart                              # start, dependency injection
test/
├── application/
│   └── orders/
│       └── order_bloc_test.dart           # test of the steps
└── domain/
    └── orders/
        └── order_test.dart                # in `ddd-shared.md`
```

**Also add, if the app needs them:** `presentation/core/` for the theme and the shared widgets, and `order_local_data_source.dart` for a cache. A feature with many actions gets one BLoC for each, in its own folder: `application/orders/order_list/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `domain/<feature>/` | The entities, the value objects, the failures and the interfaces | `domain/` only. No Flutter, no HTTP |
| `application/<feature>/` | The BLoCs with their events and states: the steps, but no rules | `domain/`, `package:bloc` and `package:equatable`. No Flutter, thus no `package:flutter_bloc` |
| `infrastructure/<feature>/` | The repositories, the data sources and the DTOs | `domain/` |
| `presentation/<feature>/` | The widgets | `application/`, `domain/` |
| `<layer>/core/` | What the features of this layer share | The same as its layer |
| `main.dart` | The place that connects the implementations | All layers |

## Good and Bad

- **Good:** all the rules of an order are in one class, and you can test them without Flutter or HTTP. The app cannot forget a failure.
- **Bad:** the most files of all options. A new feature adds a folder in each layer.

## Code

Use case: cancel an order, and show the refund first. The files of `domain/` and `infrastructure/`, the texts of the failures and the test of the rules are in `ddd-shared.md`.

The code follows the official guide of the `bloc` package:

- **`Equatable`** on each event and each state, with all fields in `props`. The BLoC ignores a state that is equal to the last one, so the screen builds less. A test can compare full states.
- **One state class with a status** when the old data stays on the screen after a failure, as here. For states that exclude each other, use a `sealed` class with one subclass for each state.
- **Names:** an event is in the past, such as `OrderCancelPressed`. The first one is `OrderStarted`.
- **`BlocProvider`** creates the BLoC in the page, and closes it. The view below it reads the BLoC.
- **`BlocBuilder`** only builds widgets. For one field of the state, use `BlocSelector`.
- **`BlocListener`** does what must occur one time: a `SnackBar`, a dialog or a navigation. For more than one, use `MultiBlocListener`.
- **`RepositoryProvider`** gives the repository to all pages. For more than one, use `MultiRepositoryProvider`.
- **`BlocObserver`** logs each change and each error of all BLoCs in one place.
- **`context.read`** is only for callbacks and `create`. In `build`, it does not see a new state.
- **No BLoC knows another BLoC.** If two need the same data, the repository gives a `Stream`, and each one reads it with `emit.forEach`.
- **`Cubit`** is enough for a simple state, such as the selected tab. It has functions and no events.

### `lib/application/core/app_bloc_observer.dart`

```dart
import 'dart:developer';

import 'package:bloc/bloc.dart';

// Sees all BLoCs of the app.
class const AppBlocObserver() extends BlocObserver {
  @override
  void onChange(BlocBase<dynamic> bloc, Change<dynamic> change) {
    super.onChange(bloc, change);
    log('${bloc.runtimeType}: $change');
  }

  @override
  void onError(BlocBase<dynamic> bloc, Object error, StackTrace stackTrace) {
    log('${bloc.runtimeType} failed', error: error, stackTrace: stackTrace);
    super.onError(bloc, error, stackTrace);
  }
}
```

### `lib/application/orders/order_event.dart`

```dart
part of 'order_bloc.dart';

// What occurred, in the past.
sealed class const OrderEvent() extends Equatable {
  @override
  List<Object?> get props => [];
}

// Raw data: the text from the link.
final class const OrderStarted(final String rawId) extends OrderEvent {
  @override
  List<Object?> get props => [rawId];
}

final class const OrderCancelPressed() extends OrderEvent;
```

### `lib/application/orders/order_state.dart`

```dart
part of 'order_bloc.dart';

enum OrderStateStatus { initial, loading, success, failure }

// Immutable: one object for the full screen.
final class const OrderState({
  final OrderStateStatus status = .initial,
  final Order? order,
  final Money? refund, // null when the user cannot cancel
  final OrderFailure? failure,
}) extends Equatable {
  // Keeps the order and the refund, and removes the old failure.
  OrderState copyWith({required OrderStateStatus status, OrderFailure? failure}) =>
      OrderState(status: status, order: order, refund: refund, failure: failure);

  @override // all fields, or the screen misses a change
  List<Object?> get props => [status, order, refund, failure];
}
```

### `lib/application/orders/order_bloc.dart`

```dart
import 'package:bloc/bloc.dart';
import 'package:equatable/equatable.dart';

import 'package:orders/domain/core/money.dart';
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_id.dart';
import 'package:orders/domain/orders/order_repository.dart';

part 'order_event.dart'; // the three files are one library
part 'order_state.dart';

class OrderBloc({
  required final OrderRepository _orderRepository, // a caller writes `orderRepository:`
  final DateTime Function() _now = DateTime.now,
}) extends Bloc<OrderEvent, OrderState> {
  this : super(const OrderState()) {
    on<OrderStarted>(_onStarted);
    on<OrderCancelPressed>(_onCancelPressed);
  }

  Future<void> _onStarted(OrderStarted event, Emitter<OrderState> emit) async {
    emit(state.copyWith(status: .loading));
    final result = switch (OrderId.parse(event.rawId)) {
      // raw data -> value object
      Ok(value: final id) => await _orderRepository.getOrder(id),
      Err(:final failure) => Err<Order, OrderFailure>(failure),
    };
    emit(switch (result) {
      Ok(value: final order) => _withOrder(order, .success),
      Err(:final failure) => state.copyWith(status: .failure, failure: failure),
    });
  }

  // The steps, but no rules.
  Future<void> _onCancelPressed(OrderCancelPressed event, Emitter<OrderState> emit) async {
    final OrderState(:status, :order, :refund) = state;
    if (status == .loading || order == null || refund == null) return; // double tap
    emit(state.copyWith(status: .loading));

    final result = switch (order.cancel(shownRefund: refund, now: _now())) {
      // 1. the entity
      Ok(value: final cancelled) => await _orderRepository.cancelOrder(cancelled), // 2. the server
      Err(:final failure) => Err<Order, OrderFailure>(failure),
    };
    emit(switch (result) {
      // 3. show the result
      Ok(value: final cancelled) => _withOrder(cancelled, .success),
      Err(:final failure) => _withOrder(await _latest(order), .failure, failure),
    });
  }

  // After a failure, the order can be shipped. With no network, the old order stays.
  Future<Order> _latest(Order order) async => switch (await _orderRepository.getOrder(order.id)) {
    Ok(value: final latest) => latest,
    Err() => order,
  };

  OrderState _withOrder(Order order, OrderStateStatus status, [OrderFailure? failure]) =>
      OrderState(status: status, order: order, refund: order.refundAt(_now()), failure: failure);
}
```

### `lib/presentation/orders/order_page.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';

import 'package:orders/application/orders/order_bloc.dart';
import 'package:orders/domain/orders/order_repository.dart';
import 'package:orders/presentation/orders/order_failure_message.dart';

// The page creates the bloc.
class const OrderPage({super.key, required final String rawId}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => BlocProvider(
    // closes the bloc with the page
    key: ValueKey(rawId), // another order gets a new bloc
    create: (context) =>
        OrderBloc(orderRepository: context.read<OrderRepository>())..add(OrderStarted(rawId)),
    child: const OrderView(),
  );
}

// Knows no rule.
class const OrderView({super.key}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: BlocListener<OrderBloc, OrderState>(
        // one time for each new status
        listenWhen: (previous, current) => previous.status != current.status,
        listener: (context, state) {
          final messenger = ScaffoldMessenger.of(context)..hideCurrentSnackBar();
          if (state case OrderState(order: _?, :final failure?)) {
            messenger.showSnackBar(SnackBar(content: Text(failure.message)));
          }
        },
        child: BlocBuilder<OrderBloc, OrderState>(
          // builds again on a new state
          builder: (context, state) => switch (state) {
            OrderState(:final order?, :final refund, :final status) => Column(
              children: [
                Text('Order #${order.id}: ${order.status.name}'),
                if (refund != null) Text('Refund: $refund'), // Money formats itself
                FilledButton(
                  onPressed: refund != null && status != .loading
                      ? () => context.read<OrderBloc>().add(const OrderCancelPressed())
                      : null,
                  child: const Text('Cancel order'),
                ),
              ],
            ),
            OrderState(:final failure?) => Text(failure.message), // the load failed
            _ => const CircularProgressIndicator(),
          },
        ),
      ),
    ),
  );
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
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';

import 'package:orders/domain/orders/order_repository.dart';
import 'package:orders/presentation/routes/router.dart';

class const App({
  super.key,
  required final OrderRepository Function() createOrderRepository, // `main.dart` selects it
}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => RepositoryProvider<OrderRepository>(
    create: (_) => createOrderRepository(),
    child: MaterialApp.router(routerConfig: router),
  );
}
```

### `lib/main.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'package:orders/application/core/app_bloc_observer.dart';
import 'package:orders/infrastructure/orders/order_remote_data_source.dart';
import 'package:orders/infrastructure/orders/order_repository_impl.dart';
import 'package:orders/presentation/core/app.dart';

void main() {
  Bloc.observer = const AppBlocObserver();
  runApp(
    App(
      // dependency injection
      createOrderRepository: () => OrderRepositoryImpl(OrderRemoteDataSource(http.Client())),
    ),
  );
}
```

### `test/application/orders/order_bloc_test.dart`

```dart
import 'package:bloc_test/bloc_test.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:orders/application/orders/order_bloc.dart';
import 'package:orders/domain/core/money.dart';
import 'package:orders/domain/core/result.dart';
import 'package:orders/domain/orders/order.dart';
import 'package:orders/domain/orders/order_failure.dart';
import 'package:orders/domain/orders/order_id.dart';
import 'package:orders/domain/orders/order_repository.dart';

class MockOrderRepository extends Mock implements OrderRepository {}

void main() {
  final placedAt = DateTime.utc(2026, 12, 27, 8);
  final order = Order(id: OrderId(1), status: .paid, total: Money(5000), placedAt: placedAt);
  final repository = MockOrderRepository();
  setUpAll(() => registerFallbackValue(order));

  blocTest<OrderBloc, OrderState>(
    'does not send the cancel when the refund changed',
    setUp: () => when(() => repository.getOrder(order.id)).thenAnswer((_) async => Ok(order)),
    build: () => OrderBloc(
      orderRepository: repository,
      now: () => placedAt.add(const Duration(hours: 25)), // the refund is now 90%
    ),
    seed: () => OrderState(
      // the user saw 100%
      status: .success,
      order: order,
      refund: Money(5000),
    ),
    act: (bloc) => bloc.add(const OrderCancelPressed()),
    expect: () => [
      // full states, because they are Equatable
      OrderState(status: .loading, order: order, refund: Money(5000)),
      OrderState(
        status: .failure,
        order: order,
        refund: Money(4500),
        failure: const RefundChanged(),
      ),
    ],
    verify: (_) => verifyNever(() => repository.cancelOrder(any())),
  );
}
```
