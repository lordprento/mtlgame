# mtlgame

Montreal open-world sandbox. Unreal Engine **5.8.2**.

## Compile failed: path longer than 260 characters

Do **not** build from `Downloads\mtlgame-cursor-add-unreal-engine-skills-...`. Copy to a short path:

1. Close Unreal.
2. Double-click **`Relocate.bat`** (copies to `C:\mtlgame`)  
   **or** copy the project yourself to `C:\mtlgame`.
3. In `C:\mtlgame`, double-click **`Rebuild.bat`**.
4. Open `C:\mtlgame\mtlgame.uproject`.

## Compile failed: NetFxSDK

Install the **.NET Framework 4.8 Developer Pack**, then rebuild:  
https://dotnet.microsoft.com/en-us/download/dotnet-framework/net48 → Developer Pack

| Key | Action |
|-----|--------|
| W / S | Throttle / brake |
| A / D | Steer |
| Space | Handbrake |
