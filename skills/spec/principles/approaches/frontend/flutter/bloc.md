# MVVM with BLoC

BLoC is like Redux for one screen: an event goes in, and a new state comes out.

## When to use

- A large team needs one strict pattern for all screens.
- You must know which event caused each state change.
- For a simple screen, use `Cubit`. It is a BLoC with functions, not event classes.

## Flow

```text
OrderScreen -> OrderCancelPressed (event) -> OrderBloc (flow) -> OrderRepository -> OrderApi -> HTTP API (rules again)
    ^                                         |      |
    |                                         |      +------> quoteCancel (rules)
    |                                         v
    +----------- BlocBuilder <----------- OrderState (order, quote)
```

The screen sends events. It does not call the rule or the repository.

## Folder hierarchy

```text
lib/
├── data/                         # shared files
│   ├── repositories/
│   │   └── order_repository.dart
│   └── services/
│       └── order_api.dart
├── domain/                       # shared files
│   ├── cancel_quote.dart         # rules
│   └── order.dart                # model
├── ui/
│   └── order/
│       ├── bloc/
│       │   ├── order_bloc.dart   # flow: event -> state
│       │   ├── order_event.dart  # what the user did
│       │   └── order_state.dart  # what the screen shows
│       └── order_screen.dart     # screen
└── main.dart                     # starts the app, dependency injection
```

**Also add, if the app needs them:** `lib/ui/core/` for the theme and the shared widgets, and `test/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `ui/<feature>/` | The screen and its state | `domain/`, `data/repositories/`, `ui/core/`. `data/services/` only to build a repository |
| `domain/` | The rules, as pure functions | Nothing of the app, no Flutter |
| `data/repositories/` | The source of the data | `domain/`, `data/services/` |
| `data/services/` | HTTP and storage | Nothing of the app |

## Good and Bad

- **Good:** you can log each event and each state change in one place, with a `BlocObserver`.
- **Bad:** more files and classes for each screen, and you must write the loading and error states.

## Code

Use case: cancel an order, and show the refund first. The files of `data/` and `domain/` are in `shared.md`.

### `lib/ui/order/bloc/order_event.dart`

```dart
sealed class OrderEvent {}                 // like a union type of Redux actions

final class OrderStarted extends OrderEvent {}

final class OrderCancelPressed extends OrderEvent {}
```

### `lib/ui/order/bloc/order_state.dart`

```dart
import '../../../domain/cancel_quote.dart';
import '../../../domain/order.dart';

final class OrderState {                   // immutable: one object for the full screen
  const OrderState({this.order, this.quote, this.error, this.busy = false});

  final Order? order;
  final CancelQuote? quote;
  final String? error;
  final bool busy;
}
```

### `lib/ui/order/bloc/order_bloc.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../data/repositories/order_repository.dart';
import '../../../domain/cancel_quote.dart';
import '../../../domain/order.dart';
import 'order_event.dart';
import 'order_state.dart';

class OrderBloc extends Bloc<OrderEvent, OrderState> {
  OrderBloc(this._repository, this._id, {DateTime Function() now = DateTime.now})
      : _now = now,
        super(const OrderState()) {
    on<OrderStarted>((event, emit) => _run(emit, () => _repository.get(_id)));
    on<OrderCancelPressed>(_cancel);
  }

  final OrderRepository _repository;
  final int _id;
  final DateTime Function() _now;

  // The flow with several steps is here.
  Future<void> _cancel(OrderCancelPressed event, Emitter<OrderState> emit) async {
    final order = state.order;
    if (order == null || state.busy) return; // ignores a double tap
    final next = _show(order, error: 'The refund changed. Check the new amount.');
    if (next.quote?.refundCents != state.quote?.refundCents) { // 1. calculate again
      return emit(next);                                       // 2. stop if it changed
    }
    await _run(emit, () async {
      await _repository.cancel(_id);                           // 3. the server decides
      return order.withStatus(OrderStatus.cancelled);          // 4. show the result
    });
  }

  Future<void> _run(Emitter<OrderState> emit, Future<Order> Function() action) async {
    final before = state.order;
    emit(OrderState(order: before, quote: state.quote, busy: true));
    try {
      emit(_show(await action()));
    } on OrderAlreadyShipped {
      emit(_show(before?.withStatus(OrderStatus.shipped), error: 'Order already shipped'));
    } on Exception {
      emit(_show(before, error: 'Try again'));
    }
  }

  // Applies the rule each time the order changes.
  OrderState _show(Order? order, {String? error}) => OrderState(
        order: order,
        quote: order == null ? null : quoteCancel(order, _now()),
        error: error,
      );
}
```

### `lib/ui/order/order_screen.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';

import 'bloc/order_bloc.dart';
import 'bloc/order_event.dart';
import 'bloc/order_state.dart';

class OrderScreen extends StatelessWidget {
  const OrderScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: BlocBuilder<OrderBloc, OrderState>( // builds again on a new state
          builder: (context, state) {
            final OrderState(:order, :quote, :error, :busy) = state; // like JS destructuring
            return Column(
              children: [
                if (order == null && error == null) const CircularProgressIndicator(),
                if (order != null && quote != null) ...[
                  Text('Order #${order.id}: ${order.status.name}'),
                  if (quote.allowed)
                    Text('Refund: \$${(quote.refundCents / 100).toStringAsFixed(2)}'),
                  FilledButton(            // onPressed: null disables the button
                    onPressed: quote.allowed && !busy
                        ? () => context.read<OrderBloc>().add(OrderCancelPressed())
                        : null,
                    child: const Text('Cancel order'),
                  ),
                ],
                if (error != null) Text(error),
              ],
            );
          },
        ),
      ),
    );
  }
}
```

### `lib/main.dart`

```dart
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'data/repositories/order_repository.dart';
import 'data/services/order_api.dart';
import 'ui/order/bloc/order_bloc.dart';
import 'ui/order/bloc/order_event.dart';
import 'ui/order/order_screen.dart';

void main() {
  runApp(
    RepositoryProvider<OrderRepository>(   // dependency injection
      create: (_) => ApiOrderRepository(OrderApi(http.Client(), 'api.example.com')),
      child: MaterialApp(
        home: BlocProvider(                // closes the bloc with the screen
          create: (context) =>
              OrderBloc(context.read<OrderRepository>(), 1)..add(OrderStarted()),
          child: const OrderScreen(),
        ),
      ),
    ),
  );
}
```
