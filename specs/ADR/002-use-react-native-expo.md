# ADR-002: Use React Native (Expo) over Flutter or Web PWA

**Status:** Accepted

## Context

Symph needs a mobile client. The dominant self-hosted media servers rely on the Subsonic API ecosystem (20+ third-party clients) rather than building their own. Symph should have a first-party mobile experience that matches the quality of Apple Music, Spotify, and YouTube Music.

## Alternatives Considered

1. **React Native + Expo**: Cross-platform (iOS + Android), Expo provides excellent tooling, OTA updates, native module access. Large talent pool.
2. **Flutter**: Single codebase, excellent performance, Material Design 3 built-in. Smaller talent pool, larger app size, different language (Dart).
3. **Web PWA (React/Vue)**: Works everywhere without installation. Limited native API access, no offline audio, no CarPlay/Android Auto, no lock screen controls.
4. **Swift (iOS) + Kotlin (Android)**: Best native experience. Two codebases, double maintenance, smaller contributor pool.
5. **Skip (Swift → Kotlin transpiler)**: Promising but immature. Risk of platform-specific bugs.

## Decision

Use **React Native with Expo** (SDK 52+) as the mobile framework.

## Tradeoffs

| Pro | Con |
|-----|-----|
| Single codebase for iOS + Android | Performance gap with native on complex animations (mitigated by Reanimated) |
| Expo SDK provides batteries-included tooling | App size larger than native (~40MB vs ~15MB) |
| OTA updates via EAS Update without App Store review | Expo's release cycle can lag behind React Native upstream |
| `react-native-track-player` is the gold standard for audio | Navigation (Expo Router) is newer and less battle-tested than React Navigation |
| Large talent pool (React developers can contribute) | |
| NativeWind provides Tailwind-like styling | |
| Easy integration with Reanimated + Gesture Handler | |

## Consequences

- Use Expo Router for navigation (file-based routing)
- Use NativeWind for styling (Tailwind on native)
- Use Zustand for state management (lightweight, TypeScript-friendly)
- Use TanStack Query for server state
- Use react-native-track-player for audio playback (supports gapless, queue, crossfade, lock screen controls)
- Design system will be custom (not HeroUI — see separate decision)
- CarPlay / Android Auto deferred to post-v1

## Rejected Options

- **Flutter**: Rejected due to smaller contributor pool and Dart language barrier for a project that expects hundreds of contributors.
- **Web PWA**: Rejected because offline audio, lock screen playback controls, and CarPlay/Android Auto are requirements that PWAs cannot fulfill on iOS.
- **Native (Swift + Kotlin)**: Rejected due to double maintenance burden for a small team.
