# mtlgame

Montreal open-world sandbox. Unreal Engine **5.8**.

## First-time setup (Windows)

You do **not** need to generate project files by hand.

1. Install **Unreal Engine 5.8** from the Epic Games Launcher (Library → Engine Versions → + → 5.8).
2. Install **Visual Studio 2022** with the workload **Game development with C++**.
3. Double-click **`Setup.bat`** in this folder.
4. Wait. The first compile takes 10–30 minutes. The Unreal Editor opens when it is done.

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
