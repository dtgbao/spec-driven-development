# MVVM with BLoC

This is the architecture of the official Flutter guide. A BLoC is the view model: an event goes in, and a new UI state comes out. `mvvm-shared.md` explains the layers.

## When to use

- Many screens use the same data, so a repository does not belong to one feature.
- The team wants the structure of the official guide.
- You must know which event caused each state change.

## Flow

```text
router (creates the BLoC) -> OrderScreen (view)
                               |      ^
            OrderCancelPressed |      | OrderState
                               v      |
                             OrderBloc (view model) --> Order.refundCentsAt (rule)
                               |      ^
                               v      | Result<Order>
                             OrderRepository (interface)
                               |      ^
                               v      | Result<OrderApiModel>
                             ApiClient (service) --> HTTP API (rules again)
```

An event replaces a **command** of the guide. The `status` of the state shows if it runs.

## Folder hierarchy

```text
lib/
├── config/
│   └── dependencies.dart                     # gives the services and repositories
├── data/                                     # by type, in `mvvm-shared.md`
│   ├── repositories/
│   │   └── order/
│   │       ├── order_repository.dart         # interface
│   │       └── order_repository_remote.dart  # API model -> model
│   └── services/
│       └── api/
│           ├── api_client.dart               # HTTP
│           └── model/
│               └── order/
│                   └── order_api_model.dart  # the form of the JSON
├── domain/                                   # in `mvvm-shared.md`
│   └── models/
│       └── order/
│           ├── order.dart                    # model, with the rule
│           └── order_exception.dart          # expected errors
├── routing/
│   ├── router.dart                           # path -> view model and screen
│   └── routes.dart                           # the paths, in `mvvm-shared.md`
├── ui/                                       # by feature
│   └── order/
│       ├── view_models/
│       │   ├── order_bloc.dart               # event -> state
│       │   ├── order_event.dart              # what the user did
│       │   └── order_state.dart              # UI state
│       └── widgets/
│           ├── order_error_message.dart      # error -> text, in `mvvm-shared.md`
│           └── order_screen.dart             # view
├── utils/
│   └── result.dart                           # in `mvvm-shared.md`
└── main.dart                                 # starts the app
test/                                         # the same folders as `lib/`
├── data/
│   └── repositories/
│       └── order/
│           └── order_repository_remote_test.dart
├── domain/
│   └── models/
│       └── order/
│           └── order_test.dart
└── ui/
    └── order/
        └── order_bloc_test.dart
testing/
└── fakes/
    └── repositories/
        └── fake_order_repository.dart
```

**Also add, if the app needs them:** `lib/ui/core/` for the theme and the shared widgets, `lib/domain/use_cases/`, `main_development.dart`, `main_staging.dart`, and a `BlocObserver` in `lib/utils/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `ui/<feature>/widgets/` | The view | Its view model, `domain/models/`, `ui/core/` |
| `ui/<feature>/view_models/` | The UI state and the BLoC | `domain/`, the interfaces of `data/repositories/`. No Flutter |
| `domain/` | The models, the rules and the use cases | `utils/`. A use case can also import the repository interfaces |
| `data/repositories/` | The source of each type of data | `data/services/`, `domain/models/`. No other repository |
| `data/services/` | HTTP, database or platform | `utils/` |
| `config/`, `routing/` | The connections and the routes | All layers |

## Good and Bad

- **Good:** each part has one task and few inputs, so a test needs only one fake. You can log each event and each state change in one place.
- **Bad:** one feature is in `ui/`, `data/` and `domain/`, and each view model has three files. Small apps get too many files.

## Code

Use case: cancel an order, and show the refund first. The files of `data/`, `domain/` and `utils/`, the texts of the errors and the fake are in `mvvm-shared.md`.

- **The router creates the view model,** as in the guide. `BlocProvider` closes it with the screen.
- **`Equatable`** on each event and each state, with all fields in `props`. The BLoC ignores a state that is equal to the last one.
- **`BlocConsumer`** has a `listener` for what must occur one time, such as a `SnackBar`, and a `builder` for the widgets. Use `BlocListener` or `BlocBuilder` if you need only one.
- **`context.read`** is only for callbacks and `create`. In `build`, it does not see a new state.
- **No BLoC knows another BLoC.** They share data through a repository.
- **`Cubit`** is enough for a simple view. Its functions are the commands of the guide.

### `lib/config/dependencies.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import '../data/repositories/order/order_repository.dart';
import '../data/repositories/order/order_repository_remote.dart';
import '../data/services/api/api_client.dart';

// A test uses other repositories in place of this widget.
class const Dependencies({super.key, required final Widget child}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => MultiRepositoryProvider(
    providers: [
      RepositoryProvider(
        create: (_) => ApiClient(http.Client()), // only for the repositories below
        dispose: (client) => client.close(),
      ),
      RepositoryProvider<OrderRepository>(
        create: (context) => OrderRepositoryRemote(context.read()),
      ),
    ],
    child: child,
  );
}
```

### `lib/ui/order/view_models/order_event.dart`

```dart
part of 'order_bloc.dart';

// What occurred, in the past.
sealed class const OrderEvent() extends Equatable {
  @override
  List<Object?> get props => [];
}

final class const OrderStarted() extends OrderEvent;

final class const OrderCancelPressed() extends OrderEvent;
```

### `lib/ui/order/view_models/order_state.dart`

```dart
part of 'order_bloc.dart';

enum OrderStateStatus { initial, loading, success, failure }

// An immutable snapshot: all that the view shows.
final class const OrderState({
  final OrderStateStatus status = .initial,
  final Order? order,
  final int? refundCents, // null when the user cannot cancel
  final Exception? error,
}) extends Equatable {
  // Keeps the order and the refund, and removes the old error.
  OrderState copyWith({required OrderStateStatus status, Exception? error}) =>
      OrderState(status: status, order: order, refundCents: refundCents, error: error);

  @override
  List<Object?> get props => [status, order, refundCents, error];
}
```

### `lib/ui/order/view_models/order_bloc.dart`

```dart
import 'package:bloc/bloc.dart';
import 'package:equatable/equatable.dart';

import '../../../data/repositories/order/order_repository.dart';
import '../../../domain/models/order/order.dart';
import '../../../domain/models/order/order_exception.dart';
import '../../../utils/result.dart';

part 'order_event.dart'; // the three files are one library
part 'order_state.dart';

class OrderBloc({
  required final OrderRepository _orderRepository, // a caller writes `orderRepository:`
  required final int _orderId,
  final DateTime Function() _now = DateTime.now,
}) extends Bloc<OrderEvent, OrderState> {
  this : super(const OrderState()) {
    on<OrderStarted>(_onStarted);
    on<OrderCancelPressed>(_onCancelPressed);
  }

  Future<void> _onStarted(OrderStarted event, Emitter<OrderState> emit) async {
    emit(state.copyWith(status: .loading));
    emit(switch (await _orderRepository.getOrder(_orderId)) {
      Ok(:final value) => _show(value),
      Error(:final error) => state.copyWith(status: .failure, error: error),
    });
  }

  Future<void> _onCancelPressed(OrderCancelPressed event, Emitter<OrderState> emit) async {
    final OrderState(:status, :order, :refundCents) = state;
    if (status == .loading || order == null || refundCents == null) return; // double tap
    emit(state.copyWith(status: .loading));
    if (order.refundCentsAt(_now()) != refundCents) {
      return emit(_show(order, const RefundChangedException()));
    }

    emit(switch (await _orderRepository.cancelOrder(order)) {
      Ok(:final value) => _show(value),
      Error(:final error) => switch (await _orderRepository.getOrder(_orderId)) {
        Ok(:final value) => _show(value, error), // the order can be shipped now
        Error() => _show(order, error), // no network: the old order stays
      },
    });
  }

  OrderState _show(Order order, [Exception? error]) => OrderState(
    status: error == null ? .success : .failure,
    order: order,
    refundCents: order.refundCentsAt(_now()),
    error: error,
  );
}
```

### `lib/ui/order/widgets/order_screen.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';

import '../view_models/order_bloc.dart';
import 'order_error_message.dart';

class const OrderScreen({super.key}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: BlocConsumer<OrderBloc, OrderState>(
        listenWhen: (previous, current) => previous.status != current.status,
        listener: (context, state) {
          // one time for each new status
          final messenger = ScaffoldMessenger.of(context)..hideCurrentSnackBar();
          if (state case OrderState(order: _?, :final error?)) {
            messenger.showSnackBar(SnackBar(content: Text(error.message)));
          }
        },
        builder: (context, state) => switch (state) {
          OrderState(:final order?, :final refundCents, :final status) => Column(
            children: [
              Text('Order #${order.id}: ${order.status.name}'),
              if (refundCents != null) Text('Refund: \$${(refundCents / 100).toStringAsFixed(2)}'),
              FilledButton(
                onPressed: refundCents != null && status != .loading
                    ? () => context.read<OrderBloc>().add(const OrderCancelPressed())
                    : null,
                child: const Text('Cancel order'),
              ),
            ],
          ),
          OrderState(:final error?) => Text(error.message), // the load failed
          _ => const CircularProgressIndicator(),
        },
      ),
    ),
  );
}
```

### `lib/routing/router.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../ui/order/view_models/order_bloc.dart';
import '../ui/order/widgets/order_screen.dart';
import 'routes.dart';

final router = GoRouter(
  initialLocation: Routes.orderWithId(1),
  routes: [
    GoRoute(
      path: Routes.order,
      builder: (context, state) {
        final id = int.parse(state.pathParameters['id']!);
        return BlocProvider(
          key: ValueKey(id), // another order gets a new view model
          create: (context) =>
              OrderBloc(orderRepository: context.read(), orderId: id)..add(const OrderStarted()),
          child: const OrderScreen(),
        );
      },
    ),
  ],
);
```

### `lib/main.dart`

```dart
import 'package:material_ui/material_ui.dart';

import 'config/dependencies.dart';
import 'routing/router.dart';

void main() => runApp(const Dependencies(child: MainApp()));

class const MainApp({super.key}) extends StatelessWidget {
  @override
  Widget build(BuildContext context) => MaterialApp.router(routerConfig: router);
}
```

### `test/ui/order/order_bloc_test.dart`

```dart
import 'package:bloc_test/bloc_test.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:orders/domain/models/order/order.dart';
import 'package:orders/domain/models/order/order_exception.dart';
import 'package:orders/ui/order/view_models/order_bloc.dart';

import '../../../testing/fakes/repositories/fake_order_repository.dart';

void main() {
  final placedAt = DateTime.utc(2026, 12, 27, 8);
  final order = Order(id: 1, status: .paid, totalCents: 5000, placedAt: placedAt);
  final repository = FakeOrderRepository(order);

  blocTest<OrderBloc, OrderState>(
    'stops when the refund changed',
    build: () => OrderBloc(
      orderRepository: repository,
      orderId: 1,
      now: () => placedAt.add(const Duration(hours: 25)), // the refund is now 90%
    ),
    seed: () => OrderState(status: .success, order: order, refundCents: 5000), // the user saw 100%
    act: (bloc) => bloc.add(const OrderCancelPressed()),
    expect: () => [
      OrderState(status: .loading, order: order, refundCents: 5000),
      OrderState(
        status: .failure,
        order: order,
        refundCents: 4500,
        error: const RefundChangedException(),
      ),
    ],
    verify: (_) => expect(repository.cancelCalls, 0),
  );
}
```
