# Stack: Windows with .NET

Checked: 2026-12-25

| Need | Options, most used first |
|---|---|
| Interface | Avalonia (also macOS and Linux) · **WinUI 3** (the choice of Microsoft) · WPF (an app that has it) |
| View models | **CommunityToolkit.Mvvm** · Prism (modules and regions) · ReactiveUI |
| Stored data | Dapper (SQL by hand) · **EF Core with SQLite** (migrations) · sqlite-net |
| Dependencies from outside | **Microsoft.Extensions.DependencyInjection** · Autofac |
| Network | **HttpClient** with Microsoft.Extensions.Http.Resilience · Refit (typed calls, with the same HttpClient) |
| Secrets | **Credential Locker** (at most 20 for each app) · DPAPI (larger data) |
| Updates | **Microsoft Store** · Velopack (outside the store) · AutoUpdater.NET |
| Tests | **xUnit** · NUnit · MSTest |
| Lint | **.NET analyzers** · SonarAnalyzer · Roslynator |
| Format | **CSharpier** · `dotnet format` |

## Layouts

- **By feature**: `src/<App>/Features/<Feature>/` with its view and view model, `src/<App>/Services/`, `src/<App>.Core/`, `tests/<App>.Tests/`
- By type (few screens): `src/<App>/Views/`, `src/<App>/ViewModels/`, `src/<App>/Services/`, `tests/<App>.Tests/`
