# mtlgame

Montreal open-world sandbox. Unreal Engine **5.8.2**.

## Unreal says “must be rebuilt manually”

That is expected. This is a C++ project and GitHub does not ship compiled `Binaries`.

1. **Close Unreal Editor.**
2. Double-click **`Rebuild.bat`** in this folder.
3. Wait 10–30 minutes. Do not close the black window.
4. When it says the rebuild succeeded, double-click **`mtlgame.uproject`**.
5. Press **Play**.

You need **Visual Studio 2022** with the workload **Game development with C++** or the rebuild will fail. Install that, then run `Rebuild.bat` again.

5.8.2 usually lives here (not in the Launcher folder):

`C:\Program Files\Epic Games\UE_5.8`

| Key | Action |
|-----|--------|
| W / S | Throttle / brake |
| A / D | Steer |
| Space | Handbrake |

If the engine is in a custom folder:

```bat
set UE58_ROOT=D:\Path\To\UE_5.8
Rebuild.bat
```
