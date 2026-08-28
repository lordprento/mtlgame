@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

title MTL Game — UE 5.8 setup
echo.
echo ============================================================
echo  MTL Game  ^|  Unreal Engine 5.8  ^|  one-click setup
echo ============================================================
echo.
echo  This script will:
echo    1. Find Unreal Engine 5.8 on this PC
echo    2. Generate Visual Studio project files
echo    3. Compile the C++ game  ^(first time: 10-30 minutes^)
echo    4. Open the Unreal Editor
echo.

set "PROJECT=%cd%\mtlgame.uproject"
set "UE_VERSION=5.8"
set "UE_ROOT="
set "EPIC_ROOT=%ProgramFiles%\Epic Games"
set "LAUNCHER_EXE=%EPIC_ROOT%\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe"

if not exist "%PROJECT%" (
	echo ERROR: mtlgame.uproject not found next to this script.
	echo Put Setup.bat in the same folder as mtlgame.uproject.
	pause
	exit /b 1
)

echo [1/4] Looking for Unreal Engine %UE_VERSION% ...
echo       Launcher is NOT the engine.
echo       Launcher: %EPIC_ROOT%\Launcher\Portal\Binaries\Win64
echo       Engine:   %EPIC_ROOT%\UE_%UE_VERSION%
echo.

:: Optional override: set UE58_ROOT before running
if defined UE58_ROOT (
	if exist "%UE58_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" set "UE_ROOT=%UE58_ROOT%"
	if not defined UE_ROOT if exist "%UE58_ROOT%\Engine\Binaries\Win64\UnrealEditor-Win64-Shipping.exe" set "UE_ROOT=%UE58_ROOT%"
)

:: Epic Launcher registry (64-bit and 32-bit views)
if not defined UE_ROOT (
	for %%K in (
		"HKLM\SOFTWARE\EpicGames\Unreal Engine\%UE_VERSION%"
		"HKLM\SOFTWARE\WOW6432Node\EpicGames\Unreal Engine\%UE_VERSION%"
	) do (
		if not defined UE_ROOT (
			for /f "tokens=2*" %%A in ('reg query %%K /v InstalledDirectory 2^>nul') do (
				if exist "%%B\Engine\Binaries\Win64\UnrealEditor.exe" set "UE_ROOT=%%B"
				if not defined UE_ROOT if exist "%%B\Engine\Binaries\Win64\UnrealEditor-Win64-Shipping.exe" set "UE_ROOT=%%B"
			)
		)
	)
)

:: Default Epic install next to the Launcher
if not defined UE_ROOT if exist "%EPIC_ROOT%\UE_%UE_VERSION%\Engine\Binaries\Win64\UnrealEditor.exe" (
	set "UE_ROOT=%EPIC_ROOT%\UE_%UE_VERSION%"
)
if not defined UE_ROOT if exist "%EPIC_ROOT%\UE_%UE_VERSION%\Engine\Binaries\Win64\UnrealEditor-Win64-Shipping.exe" (
	set "UE_ROOT=%EPIC_ROOT%\UE_%UE_VERSION%"
)

if not defined UE_ROOT (
	echo.
	echo ERROR: The Epic Games Launcher is installed, but Unreal Engine 5.8 is not.
	echo.
	echo That Win64 folder you found is the Launcher, not the editor:
	echo   %EPIC_ROOT%\Launcher\Portal\Binaries\Win64
	echo.
	echo After 5.8 is installed you should have this folder:
	echo   %EPIC_ROOT%\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe
	echo.
	echo Do this once:
	echo   1. I will open the Epic Games Launcher for you
	echo   2. Click  Unreal Engine  ^(left sidebar^)
	echo   3. Library tab  -^>  Engine Versions  -^>  plus  ^(^)^
	echo   4. Install  5.8
	echo   5. Also install Visual Studio 2022 with "Game development with C++"
	echo   6. Double-click Setup.bat again when the 5.8 download is finished
	echo.
	if exist "%LAUNCHER_EXE%" (
		start "" "%LAUNCHER_EXE%"
	) else (
		start "" "https://store.epicgames.com/en-US/download"
	)
	pause
	exit /b 1
)

echo       Found: !UE_ROOT!
echo.

echo [2/4] Checking Visual Studio C++ tools ...
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
set "HAS_MSVC="
if exist "%VSWHERE%" (
	for /f "usebackq tokens=*" %%I in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2^>nul`) do (
		set "HAS_MSVC=1"
		echo       Found: %%I
	)
)
if not defined HAS_MSVC (
	echo.
	echo WARNING: Visual Studio 2022 with C++ tools was not found.
	echo The compile step will fail until you install:
	echo   Visual Studio 2022  -^>  workload "Game development with C++"
	echo   https://visualstudio.microsoft.com/vs/community/
	echo.
	echo Press any key to try anyway, or close this window to install VS first.
	pause
)

echo.
echo [3/4] Generating project files for UE 5.8 ...

set "UVS="
for %%P in (
	"%EPIC_ROOT%\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe"
	"%ProgramFiles(x86)%\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe"
	"!UE_ROOT!\Engine\Binaries\Win64\UnrealVersionSelector-Win64-Shipping.exe"
	"!UE_ROOT!\Engine\Binaries\Win64\UnrealVersionSelector.exe"
) do (
	if not defined UVS if exist %%P set "UVS=%%~P"
)

if defined UVS (
	"!UVS!" /projectfiles "%PROJECT%"
) else (
	call "!UE_ROOT!\Engine\Build\BatchFiles\Build.bat" -projectfiles -project="%PROJECT%" -game -rocket -progress
)
if errorlevel 1 (
	echo.
	echo ERROR: Generating project files failed.
	echo Make sure Epic Games Launcher is installed and UE 5.8 finished installing.
	pause
	exit /b 1
)

echo.
echo [4/4] Compiling MtlGameEditor ^(Development, Win64^) ...
echo       First compile is slow. Leave this window open.
echo.

call "!UE_ROOT!\Engine\Build\BatchFiles\Build.bat" MtlGameEditor Win64 Development -Project="%PROJECT%" -WaitMutex -FromMsBuild
if errorlevel 1 (
	echo.
	echo ERROR: Compile failed.
	echo Typical fix: Visual Studio 2022  -^>  modify  -^>  enable
	echo "Game development with C++"  ^(Windows 10/11 SDK + MSVC v143^).
	echo.
	echo After installing, double-click Setup.bat again.
	pause
	exit /b 1
)

echo.
echo Compile succeeded. Opening the Unreal Editor ...
echo Drive the greybox: W/S throttle, A/D steer, Space handbrake.
echo Asphalt -^> ice -^> snowbank is spawned automatically. Watch the debug text over the car.
echo.

if exist "!UE_ROOT!\Engine\Binaries\Win64\UnrealEditor.exe" (
	start "" "!UE_ROOT!\Engine\Binaries\Win64\UnrealEditor.exe" "%PROJECT%"
) else (
	start "" "!UE_ROOT!\Engine\Binaries\Win64\UnrealEditor-Win64-Shipping.exe" "%PROJECT%"
)

endlocal
exit /b 0
