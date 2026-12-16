# AGENTS.md

Guidelines for coding agents working on **Jellyfin FilmAffinity Ratings Plugin** (`pport/jellyfin-plugin-filmaffinity`).

## Project Overview

- **Target platform**: Jellyfin **12** (`targetAbi: 12.0.0.0`), **.NET 10** (`net10.0`).
- **Plugin identity**:
  - Name: `FilmAffinity Ratings`
  - GUID: `a9684ec1-c7fb-4596-8256-9b49032ff42c`
  - Provider key: `FilmAffinity`
- **Core architecture**:
  - `Jellyfin.Plugin.FilmAffinity/Plugin.cs` & `PluginServiceRegistrator.cs` — plugin entrypoint, web config page registration, DI & named `HttpClient` setup.
  - `Configuration/` — `PluginConfiguration`, `ResponseParseMode`, `SyncMode`, and embedded `configPage.html`.
  - `Providers/` — `FilmAffinityMovieProvider`, `FilmAffinitySeriesProvider`, `FilmAffinityExternalId`, `FilmAffinityExternalUrlProvider`.
  - `Services/` — `WikidataFilmAffinityResolver` (Wikidata `P480` SPARQL lookup from IMDb/TMDb IDs), `FilmAffinityScoreClient` (dual JSON/HTML endpoint + title search fallback + rate-limit/429/Cloudflare handling), `FilmAffinityScoreParser`, `FilmAffinitySearchParser`, `FilmAffinityRatingService`, `FilmAffinityCacheService`, `FilmAffinityRefreshPolicy`, `FilmAffinityRefreshStateStore`.
  - `ScheduledTasks/` — `FilmAffinitySyncTask` (daily sync with `OnlyNewAndUnmatched`, `SmartRefresh`, and `RefreshAll` modes).
  - `Models/` — immutable/DTO result and state types.
  - `Jellyfin.Plugin.FilmAffinity.Tests/` — xUnit test suite (`InternalsVisibleTo` enabled on the plugin assembly).

## Build & Test

Run tests locally (if `.NET 10` SDK is installed) or via Docker:

```bash
# Local .NET 10 SDK
dotnet build Jellyfin.Plugin.FilmAffinity.slnx --configuration Release
dotnet test Jellyfin.Plugin.FilmAffinity.slnx --configuration Release --no-build

# Docker (no local SDK required)
docker run --rm -v "$PWD:/src" -w /src mcr.microsoft.com/dotnet/sdk:10.0 \
  dotnet test Jellyfin.Plugin.FilmAffinity.slnx --configuration Release
```

Always run the full test suite before committing or tagging a release.

## Code Quality & Style Conventions

- **Warnings are errors**: `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>` is enabled in both projects.
- **Nullable reference types**: `<Nullable>enable</Nullable>` everywhere.
- **Analyzers**: `<AnalysisMode>AllEnabledByDefault</AnalysisMode>` plus `StyleCop.Analyzers`, `SerilogAnalyzer`, and `SmartAnalyzers.MultithreadingAnalyzer` (configured in `.editorconfig`).
- **XML documentation**: `<GenerateDocumentationFile>true</GenerateDocumentationFile>` — all public/documented types and members must have valid XML doc comments (`/// <summary>`, `/// <inheritdoc />`, etc.) to avoid build errors.
- **Formatting**: Follow `.editorconfig` strictly (4-space indentation for C#, file-scoped namespaces, `CultureInfo.InvariantCulture` for formatting/parsing).
- **Resilience invariants**:
  - Never overwrite existing TMDb/IMDb ratings when FilmAffinity has no match or the endpoint fails.
  - Respect `ThrottleMs`, HTTP `429` cooldown/circuit-breaker, Cloudflare `403` detection, and `MinVotes`.
  - Keep `Jellyfin.Controller` and `Jellyfin.Model` with `<ExcludeAssets>runtime</ExcludeAssets>` in the plugin `.csproj` so only `Jellyfin.Plugin.FilmAffinity.dll` is packaged.

## Git, Codeberg & Forgejo Practices

- **Host**: Codeberg — `https://codeberg.org/pport/jellyfin-plugin-filmaffinity`
- **Remote (SSH)**: `git@codeberg.org:pport/jellyfin-plugin-filmaffinity.git`
- **Object format**: **SHA-256** (`extensions.objectformat=sha256`).
- **CLI**: Use `fj` (Forgejo CLI) for Codeberg operations (releases, issues, PRs, repo inspection). Never reference GitHub URLs or `gh` CLI in new code or docs.
- **Commit style**: Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`, `refactor:`, `test:`).

## Development & PR Workflow

- **Branch per change**: Create a dedicated branch from `main` for every new feature, bug fix, or chore (e.g., `feat/<topic>`, `fix/<topic>`, `chore/<topic>`). Do not push changes directly to `main`.
- **Pull Requests**: Push the branch and open a Pull Request targeting `main` (e.g., via `fj pr create`).
- **Review & Merge**: Wait for the maintainer to review and merge the PR; do not self-merge.

## Releasing

- Workflow: `.forgejo/workflows/release.yml` (Codeberg / Forgejo Actions, `runs-on: docker`).
- Trigger: Push a semver tag `vX.Y.Z` (e.g., `git tag v1.2.2 && git push origin v1.2.2`).
- What CI does:
  1. Normalizes `vX.Y.Z` to 4-part assembly version `X.Y.Z.0`.
  2. Builds and runs `dotnet test` in `Release` configuration.
  3. Packages `Jellyfin.Plugin.FilmAffinity.dll` into `jellyfin-plugin-filmaffinity_<version>.zip` and computes its MD5 checksum.
  4. Creates the Codeberg Release and uploads the `.zip` asset.
  5. Prepends the new version entry to `manifest.json` on a `chore/manifest-<tag>` branch and opens a Pull Request targeting `main`.
- **URL formats on Codeberg**:
  - Raw files: `https://codeberg.org/pport/jellyfin-plugin-filmaffinity/raw/branch/main/<path>`
  - Release assets: `https://codeberg.org/pport/jellyfin-plugin-filmaffinity/releases/download/<tag>/<zip_name>`
- **Metadata files**: Keep `build.yaml`, `manifest.json`, and `README.md` consistent (GUID, `owner: pport`, `targetAbi: 12.0.0.0`, Codeberg URLs).
