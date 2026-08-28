# UE Project Context

*Last updated: 2026-08-28*

## Engine & Project Overview
**Engine version:** UE 5.8 — Launcher or source
**Project name:** mtlgame
**Description:** Montreal-set open-world sandbox. Phase 1 is a greybox Chaos vehicle prototype (asphalt vs ice).
**Project type:** game
**Genre / domain:** open-world sandbox, on-foot + vehicle
**Target platforms:**
- Windows (60 FPS on RTX 3060)

## Module Structure
**Primary game module:** MtlGame

| Module | Type | Notes |
|--------|------|-------|
| MtlGame | Runtime | Gameplay framework, vehicle, surfaces, streaming settings |

**Key dependencies per module:**
- **MtlGame**: PublicDeps: Core, CoreUObject, Engine, InputCore, EnhancedInput, ChaosVehicles, GameplayAbilities, GameplayTags, GameplayTasks, NavigationSystem, PhysicsCore, DeveloperSettings; PrivateDeps: Slate, SlateCore

## Plugin Dependencies
**Engine plugins enabled:**
- EnhancedInput — only legal input path
- ChaosVehiclesPlugin — AWheeledVehiclePawn / UChaosWheeledVehicleMovementComponent
- GameplayAbilities — GAS reserved for later systems

**Marketplace / Fab plugins:**
- None

**Custom plugins:**
- None

## Coding Conventions
**Naming prefixes:** Standard UE (F/U/A/E/I)
**Header style:** `#pragma once`
**Log categories in use:**
- `LogMtlGame` — gameplay, streaming, vehicle surface changes
**Assertion style:** `check` for fatal invariants, `ensure` for recoverable
**Header organization:** Public/Private folders per module
**Additional rules:**
- See `.cursor/rules/01-engine-architecture.mdc`
- `TObjectPtr` for UObject members
- Cache components in `BeginPlay`
- No spatial queries in `Tick`
- No Blueprint assets until Lead TD review of this C++ greybox

## Subsystems in Use
**Gameplay framework:**
- GameMode: `AMtlGameModeBase`
- GameState: engine default (not subclassed yet)
- PlayerController: `AMtlPlayerController`
- Pawn / Character: `AMtlVehiclePawn` (Chaos wheeled vehicle)

**Subsystems:**
| Class | Type | Responsibility |
|-------|------|----------------|
| — | — | None custom yet |

**Custom systems:**
- `IHackableInterface` — abstract jack-in contract
- `UMtlWorldStreamingSettings` — outdoor vs RESO Underground WP radii
- `MtlSurface` / `EMtlPhysicalSurface` — Asphalt 1.0, Ice 0.15, Snowbank 0.4

**GAS usage:**
- Abilities: not authored yet
- Attribute Sets: not authored yet
- Key gameplay tags: `Config/DefaultGameplayTags.ini` (`MTL.Surface.*`, `MTL.World.*`)

## Build Configuration
**Build targets:** Game, Editor
**Custom macros / build flags:**
- `DefaultBuildSettings = BuildSettingsVersion.V7`
- `IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8`
- `IWYUSupport = IWYUSupport.Full` (do not use obsolete `bEnforceIWYU`)
**Third-party libraries:**
- None
**Platform-specific notes:**
- Windows: 60 FPS budget, World Partition loading range 128 m outdoor / 40 m RESO
**Engine modifications:** None

## Team Context
**Team size:** Lead TD + Cursor agents
**Source control:** Git
**Branching strategy:** feature branches `cursor/<name>-3d47`
**Code review:** Lead TD reviews C++ before Blueprint assets
**Documentation standards:** in-code comments + this context file
