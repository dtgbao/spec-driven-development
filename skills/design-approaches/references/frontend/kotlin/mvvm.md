# MVVM + one-way data flow

The official Android guide recommends a UI layer, a data layer and one-way data flow. The domain layer is optional. This example has a small one, because it has a rule. The names follow Google's guide: a verb, a noun and `UseCase`.

## When to use

- The app is for Android, or it needs new Android features immediately.
- When ViewModels repeat a flow, move it to a use-case class too.

## Flow

```text
OrdersApp (navigation) -> OrderScreen -> OrderViewModel (flow) -> OrderRepository (interface)
                               ^            |      |                    ^
                               |            |      v                    |
                               |            |  GetCancelQuoteUseCase  DefaultOrderRepository -> OrderApi -> HTTP API (rules again)
                               |            |       (rules)
                               |            v
                               +----- StateFlow<OrderUiState>
```

A `StateFlow` is like a small Zustand store: it has one current value, and the screen subscribes to it.

**Dependency injection:** `@Inject` and `@Module` tell Hilt how to make each object. Hilt writes the code that connects them. The order id comes from the route, so Hilt cannot know it. `@Assisted` marks that value.

## Folder hierarchy

```text
orders/                                   # package com.example.orders
├── data/
│   ├── model/
│   │   └── Order.kt                      # model
│   ├── network/
│   │   └── OrderApi.kt                   # HTTP
│   └── repository/
│       ├── DefaultOrderRepository.kt     # implementation
│       └── OrderRepository.kt            # interface
├── di/
│   └── DataModules.kt                    # dependency injection
├── domain/
│   └── GetCancelQuoteUseCase.kt          # rules
├── ui/
│   ├── order/
│   │   ├── OrderScreen.kt                # screen, preview
│   │   └── OrderViewModel.kt             # flow, state
│   └── OrdersApp.kt                      # navigation
├── MainActivity.kt                       # opens the UI
└── OrdersApplication.kt                  # starts Hilt
test/
└── orders/
    └── domain/
        └── GetCancelQuoteUseCaseTest.kt  # test of the rules
```

**Also add, if the app needs them:** `ui/theme/` for the colors and the type, `data/local/` for a database, and `androidTest/`.

**Larger projects also have:** `ui/theme/`, `strings.xml` for the texts, a Gradle module for each feature (`feature/order`, `core/data`), and `MainDispatcherRule` for ViewModel tests. Koin and Metro are other tools for dependency injection.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `ui/<feature>/` | The screen and its state | `domain/`, `data/model/`, `data/repository/`, `ui/theme/`. Never another feature |
| `ui/OrdersApp.kt` | The navigation | Each `ui/<feature>/` |
| `domain/` | The rules | The models and the interfaces of `data/`. No Android class |
| `data/` | The source of the data | Nothing of `ui/` or `domain/` |
| `di/` | The modules of Hilt | `data/`, `domain/` |

## Good and Bad

- **Good:** the state stays when the user turns the phone, and one object describes the full screen.
- **Bad:** more code than React for the same screen.

## Caution

- Add the permission `INTERNET` and the class `OrdersApplication` to the manifest.
- Hilt can be older than Kotlin. Hilt 2.61 stops with Kotlin 2.5.0 (`maximum supported version is 2.4.0`). Then force `org.jetbrains.kotlin:kotlin-metadata-jvm` to the version of Kotlin.

## Code

Use case: cancel an order, and show the refund first. The full path of `orders/` is `app/src/main/java/com/example/orders/`. For `test/orders/`, it is `app/src/test/java/com/example/orders/`.

### `orders/data/model/Order.kt`

```kotlin
package com.example.orders.data.model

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

### `orders/data/network/OrderApi.kt`

```kotlin
package com.example.orders.data.network

import com.example.orders.data.model.Order
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path

interface OrderApi {                       // data source: Retrofit writes the code
    @GET("orders/{id}")
    suspend fun getOrder(@Path("id") id: Long): Order

    @POST("orders/{id}/cancel")
    suspend fun cancelOrder(@Path("id") id: Long)
}
```

### `orders/data/repository/OrderRepository.kt`

```kotlin
package com.example.orders.data.repository

import com.example.orders.data.model.Order

class OrderAlreadyShippedException : Exception()

interface OrderRepository {
    suspend fun getOrder(id: Long): Order
    suspend fun cancelOrder(id: Long)
}
```

### `orders/data/repository/DefaultOrderRepository.kt`

```kotlin
package com.example.orders.data.repository

import com.example.orders.data.network.OrderApi
import java.io.IOException
import javax.inject.Inject
import retrofit2.HttpException

class DefaultOrderRepository @Inject constructor( // Hilt gives the objects
    private val orderApi: OrderApi,
) : OrderRepository {
    override suspend fun getOrder(id: Long) = call { orderApi.getOrder(id) }

    override suspend fun cancelOrder(id: Long) = call { orderApi.cancelOrder(id) }

    // The UI layer does not know HTTP codes.
    private suspend fun <T> call(block: suspend () -> T): T = try {
        block()
    } catch (e: HttpException) {
        throw if (e.code() == 409) OrderAlreadyShippedException() else IOException(e)
    }
}
```

### `orders/di/DataModules.kt`

```kotlin
package com.example.orders.di

import com.example.orders.data.network.OrderApi
import com.example.orders.data.repository.DefaultOrderRepository
import com.example.orders.data.repository.OrderRepository
import dagger.Binds
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton
import kotlin.time.Clock
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory
import retrofit2.create

@Module
@InstallIn(SingletonComponent::class)      // one object for the full app
object NetworkModule {
    @Provides
    @Singleton
    fun provideOrderApi(): OrderApi {
        val json = Json { ignoreUnknownKeys = true }
        return Retrofit.Builder()
            .baseUrl("https://api.example.com/")
            .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
            .build()
            .create()
    }

    @Provides
    fun provideClock(): Clock = Clock.System
}

@Module
@InstallIn(SingletonComponent::class)
abstract class RepositoryModule {
    @Binds                                 // interface -> implementation
    abstract fun bindOrderRepository(repository: DefaultOrderRepository): OrderRepository
}
```

### `orders/domain/GetCancelQuoteUseCase.kt`

```kotlin
package com.example.orders.domain

import com.example.orders.data.model.Order
import com.example.orders.data.model.OrderStatus
import javax.inject.Inject
import kotlin.time.Clock
import kotlin.time.Duration.Companion.hours

data class CancelQuote(val allowed: Boolean, val refundCents: Long)

// No Android and no HTTP. The clock is an input, so a test can use any time.
class GetCancelQuoteUseCase @Inject constructor(private val clock: Clock) {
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
import com.example.orders.data.model.Order
import com.example.orders.data.model.OrderStatus
import com.example.orders.data.repository.OrderAlreadyShippedException
import com.example.orders.data.repository.OrderRepository
import com.example.orders.domain.CancelQuote
import com.example.orders.domain.GetCancelQuoteUseCase
import dagger.assisted.Assisted
import dagger.assisted.AssistedFactory
import dagger.assisted.AssistedInject
import dagger.hilt.android.lifecycle.HiltViewModel
import java.io.IOException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class OrderUiState(                   // one object for the full screen
    val order: Order? = null,
    val quote: CancelQuote? = null,
    val errorMessage: String? = null,
    val isLoading: Boolean = false,
)

@HiltViewModel(assistedFactory = OrderViewModel.Factory::class)
class OrderViewModel @AssistedInject constructor(
    @Assisted private val orderId: Long,   // from the route, not from Hilt
    private val orderRepository: OrderRepository,
    private val getCancelQuote: GetCancelQuoteUseCase,
) : ViewModel() {
    private val _uiState = MutableStateFlow(OrderUiState())
    val uiState = _uiState.asStateFlow()   // read-only for the UI

    init {
        perform { orderRepository.getOrder(orderId) }
    }

    // The flow with several steps is here.
    fun cancel() {
        val state = _uiState.value
        val order = state.order ?: return
        if (state.isLoading) return             // ignores a double tap
        if (getCancelQuote(order) != state.quote) { // 1. calculate again
            return show(order, "The refund changed. Check the new amount.") // 2. stop
        }
        perform {
            orderRepository.cancelOrder(orderId) // 3. the server decides
            order.copy(status = OrderStatus.Cancelled) // 4. show the result
        }
    }

    // Applies the rule each time the order changes.
    private fun show(order: Order?, errorMessage: String? = null) {
        val quote = order?.let { getCancelQuote(it) }
        _uiState.value = OrderUiState(order, quote, errorMessage)
    }

    private fun perform(action: suspend () -> Order) {
        val before = _uiState.value.order
        _uiState.update { it.copy(isLoading = true, errorMessage = null) }
        viewModelScope.launch {            // stops when the screen closes
            try {
                show(action())
            } catch (_: OrderAlreadyShippedException) {
                show(before?.copy(status = OrderStatus.Shipped), "Order already shipped")
            } catch (_: IOException) {
                show(before, "Try again")
            }
        }
    }

    @AssistedFactory
    interface Factory {
        fun create(orderId: Long): OrderViewModel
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
import androidx.compose.ui.Modifier
import androidx.compose.ui.tooling.preview.Preview
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.example.orders.data.model.Order
import com.example.orders.data.model.OrderStatus
import com.example.orders.domain.CancelQuote
import kotlin.time.Instant

@Composable
fun OrderScreen(viewModel: OrderViewModel, modifier: Modifier = Modifier) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    OrderContent(uiState, onCancelClick = viewModel::cancel, modifier = modifier)
}

@Composable
fun OrderContent(                          // no ViewModel: easy to preview and test
    uiState: OrderUiState,
    onCancelClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val order = uiState.order
    val quote = uiState.quote
    Column(modifier) {
        if (order != null && quote != null) {
            Text("Order #${order.id}: ${order.status}")
            if (quote.allowed) Text("Refund: $%.2f".format(quote.refundCents / 100.0))
            Button(onClick = onCancelClick, enabled = quote.allowed && !uiState.isLoading) {
                Text("Cancel order")
            }
        }
        if (order == null && uiState.isLoading) CircularProgressIndicator()
        uiState.errorMessage?.let { Text(it) }
    }
}

@Preview                                   // Android Studio shows the screen without a phone
@Composable
private fun OrderContentPreview() {
    val order = Order(1, OrderStatus.Paid, 5000, Instant.parse("2026-12-27T08:00:00Z"))
    OrderContent(OrderUiState(order, CancelQuote(true, 5000)), onCancelClick = {})
}
```

### `orders/ui/OrdersApp.kt`

```kotlin
package com.example.orders.ui

import androidx.compose.runtime.Composable
import androidx.hilt.lifecycle.viewmodel.compose.hiltViewModel
import androidx.lifecycle.viewmodel.navigation3.rememberViewModelStoreNavEntryDecorator
import androidx.navigation3.runtime.NavKey
import androidx.navigation3.runtime.entryProvider
import androidx.navigation3.runtime.rememberNavBackStack
import androidx.navigation3.runtime.rememberSaveableStateHolderNavEntryDecorator
import androidx.navigation3.ui.NavDisplay
import com.example.orders.ui.order.OrderScreen
import com.example.orders.ui.order.OrderViewModel
import kotlinx.serialization.Serializable

@Serializable
data class OrderNavKey(val orderId: Long) : NavKey // like the route /orders/:orderId

@Composable
fun OrdersApp() {
    val backStack = rememberNavBackStack(OrderNavKey(orderId = 1)) // the first screen
    NavDisplay(
        backStack = backStack,
        onBack = { backStack.removeLastOrNull() },
        entryDecorators = listOf(          // each screen has its own ViewModel
            rememberSaveableStateHolderNavEntryDecorator(),
            rememberViewModelStoreNavEntryDecorator(),
        ),
        entryProvider = entryProvider {
            entry<OrderNavKey> { key ->
                OrderScreen(
                    hiltViewModel<OrderViewModel, OrderViewModel.Factory> { factory ->
                        factory.create(key.orderId)
                    },
                )
            }
        },
    )
}
```

### `orders/OrdersApplication.kt`

```kotlin
package com.example.orders

import android.app.Application
import dagger.hilt.android.HiltAndroidApp

@HiltAndroidApp                            // starts Hilt. Add this class to the manifest.
class OrdersApplication : Application()
```

### `orders/MainActivity.kt`

```kotlin
package com.example.orders

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.MaterialTheme
import com.example.orders.ui.OrdersApp
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint                         // Hilt can give objects to this screen
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme { OrdersApp() }
        }
    }
}
```

### `test/orders/domain/GetCancelQuoteUseCaseTest.kt`

```kotlin
package com.example.orders.domain

import com.example.orders.data.model.Order
import com.example.orders.data.model.OrderStatus
import kotlin.time.Clock
import kotlin.time.Duration.Companion.hours
import kotlin.time.Duration.Companion.seconds
import kotlin.time.Instant
import org.junit.Assert.assertEquals
import org.junit.Test

class GetCancelQuoteUseCaseTest {
    private val placedAt = Instant.parse("2026-12-27T08:00:00Z")
    private val order = Order(1, OrderStatus.Paid, 5000, placedAt)

    private fun quoteAt(now: Instant): CancelQuote {
        val clock = object : Clock { override fun now() = now }
        return GetCancelQuoteUseCase(clock)(order)
    }

    @Test
    fun `refund is 100 percent for 24 hours, then 90 percent`() {
        assertEquals(CancelQuote(true, 5000), quoteAt(placedAt + 24.hours))
        assertEquals(CancelQuote(true, 4500), quoteAt(placedAt + 24.hours + 1.seconds))
    }
}
```
