# Stack: iOS and macOS

Checked: 2026-12-25

| Need | Options, platform parts first, then most used first |
|---|---|
| Interface | **SwiftUI** · UIKit or AppKit (a control that SwiftUI does not have) |
| State of a screen | **`@Observable`** · Composable Architecture (many screens that share strict state rules) |
| Navigation | **NavigationStack**, NavigationSplitView |
| Network | **URLSession** with async/await · Alamofire · Swift OpenAPI Generator (the API has an OpenAPI file) |
| Stored data | **SwiftData** · Core Data (an app that has it) · GRDB (complex queries, large batches) |
| Secrets | **Keychain** · Valet |
| Dependencies from outside | **Initializers** and the SwiftUI environment · Swinject · Factory |
| Images from the network | **AsyncImage** · Kingfisher (a disk cache) · Nuke |
| Work in the background | **BackgroundTasks** |
| Updates of a macOS app | **App Store** · Sparkle (outside the store) |
| Tests | **Swift Testing** · XCTest · Snapshot Testing |
| Tests of the full app | **XCUITest** |
| Lint | **SwiftLint** |
| Format | SwiftFormat · **swift-format** (part of the toolchain) |

## Layouts

- **By feature**: `<App>/App/`, `<App>/Features/<Feature>/`, `<App>/Core/`, `<App>/Resources/`, `<App>Tests/`, `<App>UITests/`
- Local packages (more than one app target, or slow builds): `<App>/`, `Packages/<Feature>/`, `Packages/Core/`
