# MVVM + one-way data flow

The official Android guide recommends a UI layer, a data layer and one-way data flow. The domain layer is optional. This example has a small one, because it has a rule. The names follow Google's guide: a verb, a noun and `UseCase`.

## When to use

- The app is for Android, or it needs new Android features immediately.
- When ViewModels repeat a flow, move it to a use-case class too.
- Use Hilt for dependency injection when the app has many screens.

## Flow

```text
OrderScreen -> OrderViewModel (flow) -> OrderRepository (interface)
     ^            |      |                    ^
     |            |      v                    |
     |            |  GetCancelQuoteUseCase  ApiOrderRepository -> OrderApi -> HTTP API (rules again)
     |            |       (rules)
     |            v
     +----- StateFlow<OrderUiState>
```

A `StateFlow` is like a small Zustand store: it has one current value, and the screen subscribes to it.

## Folder hierarchy

```text
orders/                           # package com.example.orders
├── data/
│   ├── Order.kt                  # model
│   ├── OrderApi.kt               # HTTP
│   └── OrderRepository.kt        # interface, implementation
├── domain/
│   └── GetCancelQuoteUseCase.kt  # rules
├── ui/
│   └── order/
│       ├── OrderScreen.kt        # screen
│       └── OrderViewModel.kt     # flow, state
└── MainActivity.kt               # connects the objects
```

**Also add, if the app needs them:** `ui/theme/` for the colors and the type, `app/src/test/` and `app/src/androidTest/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `ui/<feature>/` | The screen and its state | `domain/`, `data/`, `ui/theme/`. Never another feature |
| `domain/` | The rules | The models and the interfaces of `data/`. No Android class |
| `data/` | The source of the data | Nothing of `ui/` or `domain/` |

## Good and Bad

- **Good:** the state stays when the user turns the phone, and one object describes the full screen.
- **Bad:** more code than React for the same screen.

## Caution

- Add the permission `INTERNET` to the manifest.

## Code

Use case: cancel an order, and show the refund first. The full path of `orders/` is `app/src/main/java/com/example/orders/`.

### `orders/data/Order.kt`

```kotlin
package com.example.orders.data

import kotlin.time.Instant
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
enum class OrderStatus {
    @SerialName("paid") Paid,
    @SerialName("shipped") Shipped,
    @SerialName("cancelled") Cancelled,
}

@Serializable
data class Order(                          // immutable
    val id: Long,
    val status: OrderStatus,
    val totalCents: Long,
    val placedAt: Instant,
)
```

### `orders/data/OrderApi.kt`

```kotlin
package com.example.orders.data

import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path

interface OrderApi {                       // data source: Retrofit writes the code
    @GET("orders/{id}")
    suspend fun get(@Path("id") id: Long): Order

    @POST("orders/{id}/cancel")
    suspend fun cancel(@Path("id") id: Long)
}
```

### `orders/data/OrderRepository.kt`

```kotlin
package com.example.orders.data

import java.io.IOException
import retrofit2.HttpException

class OrderAlreadyShipped : Exception()

interface OrderRepository {
    suspend fun get(id: Long): Order
    suspend fun cancel(id: Long)
}

class ApiOrderRepository(private val api: OrderApi) : OrderRepository {
    override suspend fun get(id: Long) = call { api.get(id) }

    override suspend fun cancel(id: Long) = call { api.cancel(id) }

    // The UI layer does not know HTTP codes.
    private suspend fun <T> call(block: suspend () -> T): T = try {
        block()
    } catch (e: HttpException) {
        throw if (e.code() == 409) OrderAlreadyShipped() else IOException(e)
    }
}
```

### `orders/domain/GetCancelQuoteUseCase.kt`

```kotlin
package com.example.orders.domain

import com.example.orders.data.Order
import com.example.orders.data.OrderStatus
import kotlin.time.Clock
import kotlin.time.Duration.Companion.hours

data class CancelQuote(val allowed: Boolean, val refundCents: Long)

// No Android and no HTTP. The clock is an input, so a test can use any time.
class GetCancelQuoteUseCase(private val clock: Clock = Clock.System) {
    operator fun invoke(order: Order): CancelQuote { // you call the object like a function
        if (order.status != OrderStatus.Paid) return CancelQuote(allowed = false, refundCents = 0)
        val percent = if (clock.now() - order.placedAt <= 24.hours) 100 else 90
        return CancelQuote(allowed = true, refundCents = order.totalCents * percent / 100)
    }
}
```

### `orders/ui/order/OrderViewModel.kt`

```kotlin
package com.example.orders.ui.order

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.orders.data.Order
import com.example.orders.data.OrderAlreadyShipped
import com.example.orders.data.OrderRepository
import com.example.orders.data.OrderStatus
import com.example.orders.domain.CancelQuote
import com.example.orders.domain.GetCancelQuoteUseCase
import java.io.IOException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class OrderUiState(                   // one object for the full screen
    val order: Order? = null,
    val quote: CancelQuote? = null,
    val error: String? = null,
    val busy: Boolean = false,
)

class OrderViewModel(
    private val id: Long,
    private val repository: OrderRepository,
    private val getCancelQuote: GetCancelQuoteUseCase,
) : ViewModel() {
    private val _uiState = MutableStateFlow(OrderUiState())
    val uiState = _uiState.asStateFlow()   // read-only for the UI

    init {
        perform { repository.get(id) }
    }

    // The flow with several steps is here.
    fun cancel() {
        val state = _uiState.value
        val order = state.order ?: return
        if (state.busy) return             // ignores a double tap
        if (getCancelQuote(order) != state.quote) { // 1. calculate again
            return show(order, "The refund changed. Check the new amount.") // 2. stop
        }
        perform {
            repository.cancel(id)          // 3. the server decides
            order.copy(status = OrderStatus.Cancelled) // 4. show the result
        }
    }

    // Applies the rule each time the order changes.
    private fun show(order: Order?, error: String? = null) {
        val quote = order?.let { getCancelQuote(it) }
        _uiState.value = OrderUiState(order, quote, error)
    }

    private fun perform(action: suspend () -> Order) {
        val before = _uiState.value.order
        _uiState.update { it.copy(busy = true, error = null) }
        viewModelScope.launch {            // stops when the screen closes
            try {
                show(action())
            } catch (_: OrderAlreadyShipped) {
                show(before?.copy(status = OrderStatus.Shipped), "Order already shipped")
            } catch (_: IOException) {
                show(before, "Try again")
            }
        }
    }
}
```

### `orders/ui/order/OrderScreen.kt`

```kotlin
package com.example.orders.ui.order

import androidx.compose.foundation.layout.Column
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.lifecycle.compose.collectAsStateWithLifecycle

@Composable
fun OrderScreen(viewModel: OrderViewModel) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    OrderContent(state, onCancel = viewModel::cancel)
}

@Composable
fun OrderContent(state: OrderUiState, onCancel: () -> Unit) { // no ViewModel: easy to preview
    val order = state.order
    val quote = state.quote
    Column {
        if (order != null && quote != null) {
            Text("Order #${order.id}: ${order.status}")
            if (quote.allowed) Text("Refund: $%.2f".format(quote.refundCents / 100.0))
            Button(onClick = onCancel, enabled = quote.allowed && !state.busy) {
                Text("Cancel order")
            }
        }
        if (order == null && state.busy) CircularProgressIndicator()
        state.error?.let { Text(it) }
    }
}
```

### `orders/MainActivity.kt`

```kotlin
package com.example.orders

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.MaterialTheme
import androidx.lifecycle.viewmodel.compose.viewModel
import com.example.orders.data.ApiOrderRepository
import com.example.orders.data.OrderApi
import com.example.orders.domain.GetCancelQuoteUseCase
import com.example.orders.ui.order.OrderScreen
import com.example.orders.ui.order.OrderViewModel
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory
import retrofit2.create

class MainActivity : ComponentActivity() {
    private val repository by lazy {
        val json = Json { ignoreUnknownKeys = true }
        val retrofit = Retrofit.Builder()
            .baseUrl("https://api.example.com/")
            .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
            .build()
        ApiOrderRepository(retrofit.create<OrderApi>())
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                OrderScreen(viewModel { OrderViewModel(id = 1, repository, GetCancelQuoteUseCase()) })
            }
        }
    }
}
```
