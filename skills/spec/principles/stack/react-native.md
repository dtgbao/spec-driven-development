# Stack: React Native

Checked: 2026-12-25

For the data of a server, the state of the whole app, forms, the check of an input, lint, format and types, use the table of React in the browser.

| Need | Options, most used first |
|---|---|
| Base | **Expo** · React Native with no framework (native code that Expo cannot hold) |
| Navigation | **Expo Router** · React Navigation |
| Components and design system | **Expo UI** (native look) · React Native Paper (Material) · HeroUI Native |
| Styles | **NativeWind** · Unistyles |
| Database | **expo-sqlite** with Drizzle · WatermelonDB (sync of many records) |
| Small settings | **AsyncStorage** · MMKV (fast, synchronous reads) |
| Secrets | **expo-secure-store** · react-native-keychain |
| Long lists | **FlashList** · Legend List |
| Work in the background | **expo-background-task** · react-native-background-fetch |
| Tests | **React Native Testing Library** with Jest |
| Tests of the full app | **Maestro** · Detox |

## Layouts

- **Expo Router with features**: `src/app/` with only the routes, `src/features/<feature>/`, `src/components/`, `src/lib/`, `tests/`
- Expo Router by type (few screens): `src/app/`, `src/components/`, `src/hooks/`, `src/constants/`, `tests/`
