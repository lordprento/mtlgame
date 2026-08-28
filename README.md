# mtlgame

Montreal open-world sandbox. Unreal Engine **5.8.2**.

## Compile failed: `Could not find NetFxSDK`

Unreal needs the **.NET Framework 4.8 Developer Pack**. Visual Studio Build Tools does not include it by default.

1. Double-click **`InstallPrereqs.bat`** *or* install this yourself:  
   https://dotnet.microsoft.com/en-us/download/dotnet-framework/net48  
   → **Developer Pack** (`NDP48-DevPack-ENU.exe`)
2. Close Unreal.
3. Double-click **`Rebuild.bat`**.
4. When that succeeds, open **`mtlgame.uproject`** and press Play.

The MSVC “compiler is newer than preferred” line is only a warning. The real failure is NetFxSDK.

## First-time rebuild

1. Close Unreal.
2. `InstallPrereqs.bat` (once).
3. `Rebuild.bat` (10–30 min).
4. Open `mtlgame.uproject`.

| Key | Action |
|-----|--------|
| W / S | Throttle / brake |
| A / D | Steer |
| Space | Handbrake |
