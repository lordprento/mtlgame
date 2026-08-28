# mtlgame

Montreal open-world sandbox. Unreal Engine **5.8**.

## First-time setup (Windows)

You do **not** need to generate project files by hand.

The folder `C:\Program Files\Epic Games\Launcher\Portal\Binaries\Win64` is the **Epic Games Launcher**, not the engine. Unreal Editor lives at `C:\Program Files\Epic Games\UE_5.8\` after you install 5.8.

1. Open the Epic Games Launcher.
2. **Unreal Engine** (left sidebar) → **Library** → Engine Versions → **+** → install **5.8**.
3. Install **Visual Studio 2022** with the workload **Game development with C++**.
4. Double-click **`Setup.bat`** in this folder.
5. Wait. The first compile takes 10–30 minutes. The Unreal Editor opens when it is done.

If 5.8 is missing, `Setup.bat` opens the Launcher for you and tells you what to click.

Press **Play**. A greybox asphalt → ice → snowbank strip is created automatically.

| Key | Action |
|-----|--------|
| W / S | Throttle / brake |
| A / D | Steer |
| Space | Handbrake |
| Gamepad left stick | Steer |
| Triggers | Throttle / brake |
| B / Circle | Handbrake |

The floating debug text over the car is speed, surface (`PhysMat_Ice` / Asphalt / Snowbank), friction, and wheel slip.

If `Setup.bat` cannot find the engine (custom install path):

```bat
set UE58_ROOT=D:\Path\To\UE_5.8
Setup.bat
```
