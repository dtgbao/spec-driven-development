# MVVM with BLoC

BLoC is like Redux for one screen: an event goes in, and a new state comes out.

## When to use

- A large team needs one strict pattern for all screens.
- You must know which event caused each state change.
- For a simple screen, use `Cubit`. It is a BLoC with functions, not event classes.

## Flow

```text
router -> OrderPage (creates the bloc)
              |
              v
          OrderView -> OrderCancelPressed (event) -> OrderBloc (flow) -> OrderRepository -> OrderApi -> HTTP API (rules again)
              ^                                       |      |
              |                                       |      +------> quoteCancel (rules)
              |                                       v
              +----------- BlocBuilder <--------- OrderState (status, order, quote)
```

The view sends events. It does not call the rule or the repository.

The names follow the examples of the `bloc` package: `OrderPage` creates the bloc, and `OrderView` reads it. An event name says what occurred, such as `OrderCancelPressed`.

## Folder hierarchy

```text
lib/
├── features/
│   └── orders/
│       ├── data/                           # in `shared.md`
│       │   ├── order_api.dart              # HTTP
│       │   ├── order_repository.dart       # interface
│       │   └── order_repository_impl.dart  # HTTP answer -> model
│       ├── domain/                         # in `shared.md`
│       │   ├── cancel_quote.dart           # rules
│       │   └── order.dart                  # model
│       └── presentation/
│           ├── bloc/
│           │   ├── order_bloc.dart         # flow: event -> state
│           │   ├── order_event.dart        # what the user did
│           │   └── order_state.dart        # what the screen shows
│           └── view/
│               └── order_page.dart         # screen
├── routing/
│   └── router.dart                         # routes
├── app.dart                                # MaterialApp, dependency injection
└── main.dart                               # starts the app
test/
└── features/orders/
    ├── domain/
    │   └── cancel_quote_test.dart          # in `shared.md`
    └── presentation/bloc/
        └── order_bloc_test.dart            # test of the flow
```

**Also add, if the app needs them:** `lib/core/` for the theme, the shared widgets and the shared models.

**Larger projects also have:** a `BlocObserver` to log each change, `get_it` for dependency injection, and `freezed` to make the event and state code.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `features/<feature>/presentation/` | The screen and its state | `domain/`, `core/`, and the interfaces in `data/` |
| `features/<feature>/domain/` | The rules, as pure functions | Nothing of the app, no Flutter |
| `features/<feature>/data/` | HTTP, and the source of the data | `domain/` |
| `routing/`, `app.dart` | The routes and the start | `presentation/` of each feature. `app.dart` also connects the implementations of `data/` |
| `core/` | The theme and the shared parts | Nothing of a feature |

## Good and Bad

- **Good:** you can log each event and each state change in one place, with a `BlocObserver`.
- **Bad:** more files and classes for each screen, and you must write the loading and error states.

## Code

Use case: cancel an order, and show the refund first. The files of `data/` and `domain/`, and the test of the rules, are in `shared.md`.

### `lib/features/orders/presentation/bloc/order_event.dart`

```dart
part of 'order_bloc.dart';

sealed class OrderEvent extends Equatable { // like a union type of Redux actions
  const OrderEvent();

  @override
  List<Object?> get props => [];
}

final class OrderStarted extends OrderEvent {
  const OrderStarted();
}

final class OrderCancelPressed extends OrderEvent {
  const OrderCancelPressed();
}
```

### `lib/features/orders/presentation/bloc/order_state.dart`

```dart
part of 'order_bloc.dart';

enum OrderStateStatus { loading, success, failure }

final class OrderState extends Equatable { // immutable: one object for the full screen
  const OrderState({
    this.status = OrderStateStatus.loading,
    this.order,
    this.quote,
    this.errorMessage,
  });

  final OrderStateStatus status;
  final Order? order;
  final CancelQuote? quote;
  final String? errorMessage;

  OrderState copyWith({
    required OrderStateStatus status,
    Order? order,
    CancelQuote? quote,
    String? errorMessage,
  }) =>
      OrderState(
        status: status,
        order: order ?? this.order,
        quote: quote ?? this.quote,
        errorMessage: errorMessage,        // each new state removes the old message
      );

  @override
  List<Object?> get props => [status, order, quote, errorMessage];
}
```

### `lib/features/orders/presentation/bloc/order_bloc.dart`

```dart
import 'package:equatable/equatable.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../data/order_repository.dart';
import '../../domain/cancel_quote.dart';
import '../../domain/order.dart';

part 'order_event.dart';                   // the three files are one library
part 'order_state.dart';

class OrderBloc extends Bloc<OrderEvent, OrderState> {
  OrderBloc({
    required OrderRepository orderRepository,
    required int orderId,
    DateTime Function() now = DateTime.now,
  })  : _orderRepository = orderRepository,
        _orderId = orderId,
        _now = now,
        super(const OrderState()) {
    on<OrderStarted>(_onStarted);
    on<OrderCancelPressed>(_onCancelPressed);
  }

  final OrderRepository _orderRepository;
  final int _orderId;
  final DateTime Function() _now;

  Future<void> _onStarted(OrderStarted event, Emitter<OrderState> emit) =>
      _run(emit, () => _orderRepository.getOrder(_orderId));

  // The flow with several steps is here.
  Future<void> _onCancelPressed(
    OrderCancelPressed event,
    Emitter<OrderState> emit,
  ) async {
    final order = state.order;
    if (order == null || state.status == OrderStateStatus.loading) return; // double tap
    final quote = quoteCancel(order, _now());        // 1. calculate again
    if (quote != state.quote) {                      // 2. stop if it changed
      return emit(state.copyWith(
        status: OrderStateStatus.failure,
        quote: quote,
        errorMessage: 'The refund changed. Check the new amount.',
      ));
    }
    await _run(emit, () async {
      await _orderRepository.cancelOrder(_orderId);  // 3. the server decides
      return order.copyWith(status: OrderStatus.cancelled); // 4. show the result
    });
  }

  Future<void> _run(Emitter<OrderState> emit, Future<Order> Function() action) async {
    emit(state.copyWith(status: OrderStateStatus.loading));
    try {
      emit(_withOrder(await action(), OrderStateStatus.success));
    } on OrderAlreadyShippedException {
      final shipped = state.order!.copyWith(status: OrderStatus.shipped);
      emit(_withOrder(shipped, OrderStateStatus.failure, 'Order already shipped'));
    } on Exception {
      emit(state.copyWith(status: OrderStateStatus.failure, errorMessage: 'Try again'));
    }
  }

  // Applies the rule each time the order changes.
  OrderState _withOrder(Order order, OrderStateStatus status, [String? errorMessage]) =>
      state.copyWith(
        status: status,
        order: order,
        quote: quoteCancel(order, _now()),
        errorMessage: errorMessage,
      );
}
```

### `lib/features/orders/presentation/view/order_page.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';

import '../../data/order_repository.dart';
import '../bloc/order_bloc.dart';

class OrderPage extends StatelessWidget {  // the page creates the bloc
  const OrderPage({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context) => BlocProvider( // closes the bloc with the page
        create: (context) => OrderBloc(
          orderRepository: context.read<OrderRepository>(),
          orderId: id,
        )..add(const OrderStarted()),
        child: const OrderView(),
      );
}

class OrderView extends StatelessWidget {  // the view reads the bloc
  const OrderView({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: BlocBuilder<OrderBloc, OrderState>( // builds again on a new state
          builder: (context, state) {
            final OrderState(:order, :quote, :errorMessage) = state; // like JS destructuring
            final isLoading = state.status == OrderStateStatus.loading;
            return Column(
              children: [
                if (order == null && isLoading) const CircularProgressIndicator(),
                if (order != null && quote != null) ...[
                  Text('Order #${order.id}: ${order.status.name}'),
                  if (quote.allowed)
                    Text('Refund: \$${(quote.refundCents / 100).toStringAsFixed(2)}'),
                  FilledButton(            // onPressed: null disables the button
                    onPressed: quote.allowed && !isLoading
                        ? () => context.read<OrderBloc>().add(const OrderCancelPressed())
                        : null,
                    child: const Text('Cancel order'),
                  ),
                ],
                if (errorMessage != null) Text(errorMessage),
              ],
            );
          },
        ),
      ),
    );
  }
}
```

### `lib/routing/router.dart`

```dart
import 'package:go_router/go_router.dart';

import '../features/orders/presentation/view/order_page.dart';

final router = GoRouter(
  initialLocation: '/orders/1',
  routes: [
    GoRoute(
      path: '/orders/:id',
      builder: (context, state) =>
          OrderPage(id: int.parse(state.pathParameters['id']!)),
    ),
  ],
);
```

### `lib/app.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'features/orders/data/order_api.dart';
import 'features/orders/data/order_repository.dart';
import 'features/orders/data/order_repository_impl.dart';
import 'routing/router.dart';

class App extends StatelessWidget {
  const App({super.key});

  @override
  Widget build(BuildContext context) => RepositoryProvider<OrderRepository>(
        create: (_) => OrderRepositoryImpl(OrderApi(http.Client())), // dependency injection
        child: MaterialApp.router(routerConfig: router),
      );
}
```

### `lib/main.dart`

```dart
import 'package:material_ui/material_ui.dart';

import 'app.dart';

void main() => runApp(const App());
```

### `test/features/orders/presentation/bloc/order_bloc_test.dart`

```dart
import 'package:bloc_test/bloc_test.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:orders/features/orders/data/order_repository.dart';
import 'package:orders/features/orders/domain/cancel_quote.dart';
import 'package:orders/features/orders/domain/order.dart';
import 'package:orders/features/orders/presentation/bloc/order_bloc.dart';

class MockOrderRepository extends Mock implements OrderRepository {}

void main() {
  final placedAt = DateTime.utc(2026, 12, 27, 8);
  final order =
      Order(id: 1, status: OrderStatus.paid, totalCents: 5000, placedAt: placedAt);
  final repository = MockOrderRepository();

  blocTest<OrderBloc, OrderState>(
    'stops when the refund changed',
    build: () => OrderBloc(
      orderRepository: repository,
      orderId: 1,
      now: () => placedAt.add(const Duration(hours: 25)), // the refund is now 90%
    ),
    seed: () => OrderState(                // the user saw 100%
      status: OrderStateStatus.success,
      order: order,
      quote: const CancelQuote(allowed: true, refundCents: 5000),
    ),
    act: (bloc) => bloc.add(const OrderCancelPressed()),
    expect: () => [
      isA<OrderState>().having((s) => s.quote?.refundCents, 'refund', 4500),
    ],
    verify: (_) => verifyNever(() => repository.cancelOrder(1)),
  );
}
```
