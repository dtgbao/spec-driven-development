# Stack: Android

Checked: 2026-12-25

| Need | Options, platform parts first, then most used first |
|---|---|
| Interface | **Compose with Material 3** · Views (an app that has them) |
| State of a screen | **ViewModel with StateFlow** · Decompose (shared with iOS) · Circuit |
| Navigation | **Navigation 3** · Navigation Compose (an app that has it) · Voyager |
| Network | **Retrofit** · Ktor client (shared with iOS) · Apollo (GraphQL) |
| Stored data | **Room 3** · SQLDelight · ObjectBox |
| Small settings | **DataStore** |
| Secrets | **Android Keystore** · Tink. EncryptedSharedPreferences is deprecated |
| Dependencies from outside | **Hilt** · Koin (shared with iOS) · Metro |
| Images from the network | Glide · **Coil** (made for Compose) |
| Work in the background | **WorkManager** · a foreground service (work that the user sees) |
| Tests | **JUnit** and Compose tests, with Mockito or MockK |
| Lint | **Android Lint** with detekt |
| Format | **ktlint** · ktfmt |

## Layouts

- **One module, by feature**: `app/src/main/java/<package>/` with `ui/<feature>/`, `data/` and `domain/`, then `app/src/test/` and `app/src/androidTest/`
- Modules (a large app, more than one team): `app/`, `feature/<feature>/`, `core/data/`, `core/ui/`
