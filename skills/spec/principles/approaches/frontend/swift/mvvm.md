# MVVM by feature

Apple gives tools for state, but no official architecture. MVVM is a common choice. Many Swift projects have the folders `Models`, `Networking` and `Services`. Here, the rule is a method on the model.

Most projects keep the view and its ViewModel together. Some have one `Views` folder and one `ViewModels` folder for the full app.

## When to use

- The app is only for Apple platforms, or it needs new iOS features immediately.
- For a very small screen, use `@State` in the view and no ViewModel. Keep the rules in `Models/`.
- Use TCA (The Composable Architecture) when a large app needs strict one-way data flow. It is like Redux.

## Flow

```text
OrderView -> OrderViewModel (flow, state) -> OrderService (protocol)
    ^            |      |                          ^
    |            |      v                          |
    |            |  Order.cancelQuote      DefaultOrderService -> APIClient -> HTTP API (rules again)
    |            |     (rules)             MockOrderService (previews, tests)
    |            v
    +------ @Observable
```

`@Observable` works like MobX. SwiftUI records which properties the view reads, and updates only that view.

## Folder hierarchy

```text
Orders/
├── App/
│   └── OrdersApp.swift           # starts the app, connects the objects
├── Features/
│   └── Order/
│       ├── OrderView.swift       # screen, preview
│       └── OrderViewModel.swift  # flow, state
├── Models/
│   └── Order.swift               # model, rules
├── Networking/
│   └── APIClient.swift           # HTTP for all services
└── Services/
    ├── MockOrderService.swift    # for previews and tests
    └── OrderService.swift        # protocol, implementation, errors
OrdersTests/
└── OrderTests.swift              # test of the rules
```

**Also add, if the app needs them:** `Core/` for shared views, `Resources/` for images and texts, and `OrdersUITests/`.

**Larger projects also have:** an `Extensions` folder, coordinators or a router for navigation, and Swift packages for each feature. Many older projects use `ObservableObject` and `@StateObject` in place of `@Observable`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `App/` | The start, and the place that connects the objects | Each folder |
| `Features/<Feature>/` | The view and its view model | `Models/`, `Services/`, `Core/`. Never another feature |
| `Models/` | Each rule, as a method of its model | Foundation only |
| `Services/` | The source of the data, behind a protocol | `Models/`, `Networking/` |
| `Networking/` | HTTP for all services | Foundation only |

Swift has no imports inside a target. The review checks which types a folder uses.

## Good and Bad

- **Good:** little code, and the compiler finds many thread errors.
- **Bad:** it is only for Apple platforms, and `@Observable` needs iOS 17 or later.

## Caution

- In Xcode 27, `@State` is a macro. If you set a `@State` property in `init`, do not give it a default value. The default value wins.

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

### `Orders/Networking/APIClient.swift`

```swift
import Foundation

enum APIError: Error {
    case status(Int)
}

// One place for the base URL, the login token, JSON and HTTP errors.
struct APIClient: Sendable {
    let baseURL: URL

    func get<Value: Decodable>(_ path: String) async throws -> Value {
        let data = try await send("GET", path)
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(Value.self, from: data)
    }

    func post(_ path: String) async throws {
        _ = try await send("POST", path)
    }

    private func send(_ method: String, _ path: String) async throws -> Data {
        var request = URLRequest(url: baseURL.appending(path: path))
        request.httpMethod = method
        let (data, response) = try await URLSession.shared.data(for: request)
        let status = (response as? HTTPURLResponse)?.statusCode ?? 0
        guard (200..<300).contains(status) else { throw APIError.status(status) }
        return data
    }
}
```

### `Orders/Services/OrderService.swift`

```swift
import Foundation

enum OrderError: LocalizedError {          // the message is for the user
    case alreadyShipped, refundChanged

    var errorDescription: String? {
        switch self {
        case .alreadyShipped: "Order already shipped"
        case .refundChanged: "The refund changed. Check the new amount."
        }
    }
}

protocol OrderService: Sendable {          // like a TypeScript interface
    func fetchOrder(id: Int) async throws -> Order
    func cancelOrder(id: Int) async throws
}

struct DefaultOrderService: OrderService {
    let apiClient: APIClient

    func fetchOrder(id: Int) async throws -> Order {
        try await apiClient.get("orders/\(id)")
    }

    func cancelOrder(id: Int) async throws {
        do {
            try await apiClient.post("orders/\(id)/cancel")
        } catch APIError.status(409) {
            throw OrderError.alreadyShipped
        }
    }
}
```

### `Orders/Services/MockOrderService.swift`

```swift
import Foundation

struct MockOrderService: OrderService {    // for previews and tests: no network
    var order = Order(id: 1, status: .paid, totalCents: 5000, placedAt: .now)

    func fetchOrder(id: Int) async throws -> Order { order }
    func cancelOrder(id: Int) async throws {}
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
    private(set) var isLoading = false

    private let orderID: Int
    private let orderService: any OrderService
    private let now: () -> Date

    init(
        orderID: Int,
        orderService: any OrderService,
        now: @escaping () -> Date = { Date() }
    ) {
        self.orderID = orderID
        self.orderService = orderService
        self.now = now
    }

    func load() async {
        await run { try await self.orderService.fetchOrder(id: self.orderID) }
    }

    // The flow with several steps is here.
    func cancel() async {
        guard let order, !isLoading else { return } // ignores a double tap
        let shown = quote
        show(order)                        // 1. calculate again
        guard quote == shown else {        // 2. stop if it changed
            errorMessage = OrderError.refundChanged.localizedDescription
            return
        }
        await run {
            // 3. the server decides
            try await self.orderService.cancelOrder(id: self.orderID)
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
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }        // runs when the function ends
        do {
            let order = try await action()
            show(order)
        } catch let error as OrderError {
            if var order {                 // the server says: already shipped
                order.status = .shipped
                show(order)
            }
            errorMessage = error.localizedDescription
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
                .disabled(!quote.allowed || viewModel.isLoading)
            } else if viewModel.isLoading {
                ProgressView()
            }
            if let message = viewModel.errorMessage {
                Text(message)
            }
        }
        .task { await viewModel.load() }   // starts when the view appears
    }
}

#Preview {                                 // Xcode shows the screen without a phone
    OrderView(viewModel: OrderViewModel(orderID: 1, orderService: MockOrderService()))
}
```

### `Orders/App/OrdersApp.swift`

```swift
import SwiftUI

@main
struct OrdersApp: App {
    private let orderService = DefaultOrderService(
        apiClient: APIClient(baseURL: URL(string: "https://api.example.com")!)
    )

    var body: some Scene {
        WindowGroup {
            NavigationStack {
                OrderView(viewModel: OrderViewModel(orderID: 1, orderService: orderService))
            }
        }
    }
}
```

### `OrdersTests/OrderTests.swift`

```swift
import Foundation
import Testing

@testable import Orders

struct OrderTests {
    private let placedAt = Date(timeIntervalSince1970: 0)

    @Test func refundIs90PercentAfter24Hours() {
        let order = Order(id: 1, status: .paid, totalCents: 5000, placedAt: placedAt)
        let day = placedAt.addingTimeInterval(24 * 3600)
        #expect(order.cancelQuote(now: day).refundCents == 5000)
        #expect(order.cancelQuote(now: day.addingTimeInterval(1)).refundCents == 4500)
    }
}
```
