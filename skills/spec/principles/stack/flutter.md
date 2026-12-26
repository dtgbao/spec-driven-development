# Stack: Flutter

Checked: 2026-12-25

| Need | Options, most used first |
|---|---|
| Components and design system | **Material** · Cupertino (an iOS look) |
| State of a screen | **Riverpod** · Bloc (a large team with strict events) · provider (the choice of the Flutter docs) |
| Navigation | **go_router** · auto_route |
| Network | http (a few simple calls) · **dio** (cancel, retry, interceptors) · retrofit (on top of dio) |
| Stored data | sqflite · **drift** (typed queries and migrations) · hive_ce (keys and values) |
| Small settings | **shared_preferences** |
| Data classes | **json_serializable** and **freezed**, used together |
| Dependencies from outside | **Riverpod** · get_it (with Bloc) · provider |
| Secrets | **flutter_secure_storage** |
| Images from the network | **cached_network_image** |
| Work in the background | **workmanager** · background_fetch |
| Tests | **flutter_test** with mocktail · flutter_test with mockito |
| Tests of the full app | **Patrol** |
| Lint | **flutter_lints** · very_good_analysis (strict) |
| Format | **`dart format`** |

## Layouts

- **Screens by feature, data by type** (the Flutter docs): `lib/ui/<feature>/`, `lib/ui/core/`, `lib/domain/`, `lib/data/repositories/`, `lib/data/services/`, `test/`
- By feature: `lib/features/<feature>/` with its data and screens, `lib/core/`, `test/`
