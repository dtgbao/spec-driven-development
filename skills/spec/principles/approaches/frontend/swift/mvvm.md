# MVVM by feature

Apple gives tools for state, but no official architecture. MVVM is a common choice. Many SwiftUI projects have a `Models` folder. Here, the rule is a method on the model.

## When to use

- The app is only for Apple platforms, or it needs new iOS features immediately.
- For a very small screen, use `@State` in the view and no ViewModel. Keep the rules in `Models/`.
- Use TCA (The Composable Architecture) when a large app needs strict one-way data flow. It is like Redux.

## Flow

```text
OrderView -> OrderViewModel (flow, state) -> OrderRepository (protocol)
    ^            |      |                          ^
    |            |      v                          |
    |            |  Order.cancelQuote      APIOrderRepository -> HTTP API (rules again)
    |            |     (rules)
    |            v
    +------ @Observable
```

`@Observable` works like MobX. SwiftUI records which properties the view reads, and updates only that view.

## Folder hierarchy

```text
Orders/
├── App/
│   └── OrdersApp.swift           # starts the app
├── Data/
│   └── OrderRepository.swift     # protocol, HTTP
├── Features/
│   └── Order/
│       ├── OrderView.swift       # screen
│       └── OrderViewModel.swift  # flow, state
└── Models/
    └── Order.swift               # model, rules
```

**Also add, if the app needs them:** `Core/` for shared views, `Resources/` for images and texts, and one test target for each kind of test.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `Features/<Feature>/` | The view and its view model | `Models/`, `Data/`, `Core/`. Never another feature |
| `Models/` | Each rule, as a method of its model | Foundation only |
| `Data/` | HTTP and storage | `Models/` |

Swift has no imports inside a target. The review checks which types a folder uses.

## Good and Bad

- **Good:** little code, and the compiler finds many thread errors.
- **Bad:** it is only for Apple platforms, and `@Observable` needs iOS 17 or later.

## Caution

- in Xcode 27, `@State` is a macro. If you set a `@State` property in `init`, do not give it a default value. The default value wins.

## Code

Use case: cancel an order, and show the refund first.

### `Orders/Models/Order.swift`

```swift
import Foundation

enum OrderStatus: String, Codable, Sendable {
    case paid, shipped, cancelled
}

struct Order: Codable, Identifiable, Sendable { // struct: a copy, not a reference
    let id: Int
    var status: OrderStatus
    let totalCents: Int
    let placedAt: Date
}

struct CancelQuote: Equatable, Sendable {
    let allowed: Bool
    let refundCents: Int
}

// Pure code: no SwiftUI, no HTTP. `now` is an input, so a test can use any time.
extension Order {
    func cancelQuote(now: Date) -> CancelQuote {
        guard status == .paid else {
            return CancelQuote(allowed: false, refundCents: 0)
        }
        let hours = now.timeIntervalSince(placedAt) / 3600
        let percent = hours <= 24 ? 100 : 90
        return CancelQuote(allowed: true, refundCents: totalCents * percent / 100)
    }
}
```

### `Orders/Data/OrderRepository.swift`

```swift
import Foundation

struct OrderAlreadyShipped: Error {}

protocol OrderRepository: Sendable {       // like a TypeScript interface
    func order(id: Int) async throws -> Order
    func cancel(id: Int) async throws
}

struct APIOrderRepository: OrderRepository {
    let baseURL: URL

    func order(id: Int) async throws -> Order {
        let data = try await send("GET", "orders/\(id)")
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(Order.self, from: data)
    }

    func cancel(id: Int) async throws {
        _ = try await send("POST", "orders/\(id)/cancel")
    }

    private func send(_ method: String, _ path: String) async throws -> Data {
        var request = URLRequest(url: baseURL.appending(path: path))
        request.httpMethod = method
        let (data, response) = try await URLSession.shared.data(for: request)
        switch (response as? HTTPURLResponse)?.statusCode {
        case .some(200..<300): return data
        case .some(409): throw OrderAlreadyShipped()
        default: throw URLError(.badServerResponse)
        }
    }
}
```

### `Orders/Features/Order/OrderViewModel.swift`

```swift
import Foundation
import Observation

@MainActor                                 // all state changes are on the UI thread
@Observable                                // SwiftUI tracks each property that a view reads
final class OrderViewModel {
    private(set) var order: Order?
    private(set) var quote: CancelQuote?
    private(set) var errorMessage: String?
    private(set) var isBusy = false

    private let id: Int
    private let repository: any OrderRepository
    private let now: () -> Date

    init(id: Int, repository: any OrderRepository, now: @escaping () -> Date = { Date() }) {
        self.id = id
        self.repository = repository
        self.now = now
    }

    func load() async {
        await run { try await self.repository.order(id: self.id) }
    }

    // The flow with several steps is here.
    func cancel() async {
        guard let order, !isBusy else { return } // ignores a double tap
        let shown = quote
        show(order)                        // 1. calculate again
        guard quote == shown else {        // 2. stop if it changed
            errorMessage = "The refund changed. Check the new amount."
            return
        }
        await run {
            try await self.repository.cancel(id: self.id) // 3. the server decides
            var cancelled = order
            cancelled.status = .cancelled
            return cancelled               // 4. show the result
        }
    }

    // Applies the rule each time the order changes.
    private func show(_ order: Order) {
        self.order = order
        quote = order.cancelQuote(now: now())
    }

    private func run(_ action: @MainActor () async throws -> Order) async {
        isBusy = true
        errorMessage = nil
        defer { isBusy = false }           // runs when the function ends
        do {
            let order = try await action()
            show(order)
        } catch is OrderAlreadyShipped {
            if var order {
                order.status = .shipped
                show(order)
            }
            errorMessage = "Order already shipped"
        } catch {
            errorMessage = "Try again"
        }
    }
}
```

### `Orders/Features/Order/OrderView.swift`

```swift
import SwiftUI

struct OrderView: View {
    @State private var viewModel: OrderViewModel // SwiftUI keeps this object

    init(viewModel: OrderViewModel) {
        self.viewModel = viewModel
    }

    var body: some View {
        VStack {
            if let order = viewModel.order, let quote = viewModel.quote {
                Text("Order #\(order.id): \(order.status.rawValue)")
                if quote.allowed {
                    Text("Refund: \(Double(quote.refundCents) / 100, format: .currency(code: "USD"))")
                }
                Button("Cancel order") {
                    Task { await viewModel.cancel() }
                }
                .disabled(!quote.allowed || viewModel.isBusy)
            } else if viewModel.isBusy {
                ProgressView()
            }
            if let message = viewModel.errorMessage {
                Text(message)
            }
        }
        .task { await viewModel.load() }   // starts when the view appears
    }
}
```

### `Orders/App/OrdersApp.swift`

```swift
import SwiftUI

@main
struct OrdersApp: App {
    private let repository = APIOrderRepository(baseURL: URL(string: "https://api.example.com")!)

    var body: some Scene {
        WindowGroup {
            OrderView(viewModel: OrderViewModel(id: 1, repository: repository))
        }
    }
}
```
