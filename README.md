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

If rebuild fails, run **`Diagnose.bat`** and send the full text it prints (not only `Result: Failed`).

Engine `C4996` deprecation warnings inside `UE_5.8\Engine\Source\...` are Epic’s. Ignore them.

After pulling this branch into `C:\mtlgame`, run **`Rebuild.bat`** again. `MtlGame.h` now lives under `Source/MtlGame/Public/` (UBT does not search the module root).

| Key | Action |
|-----|--------|
| W / S | Throttle / brake |
| A / D | Steer |
| Space | Handbrake |
