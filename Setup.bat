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

if not exist "%PROJECT%" (
	echo ERROR: mtlgame.uproject not found next to this script.
	echo Put Setup.bat in the same folder as mtlgame.uproject.
	pause
	exit /b 1
)

echo [1/4] Looking for Unreal Engine %UE_VERSION% ...

:: Epic Launcher registry (64-bit and 32-bit views)
for %%K in (
	"HKLM\SOFTWARE\EpicGames\Unreal Engine\%UE_VERSION%"
	"HKLM\SOFTWARE\WOW6432Node\EpicGames\Unreal Engine\%UE_VERSION%"
) do (
	if not defined UE_ROOT (
		for /f "tokens=2*" %%A in ('reg query %%K /v InstalledDirectory 2^>nul') do (
			if exist "%%B\Engine\Binaries\Win64\UnrealEditor.exe" set "UE_ROOT=%%B"
		)
	)
)

:: Common install folders
if not defined UE_ROOT if exist "%ProgramFiles%\Epic Games\UE_%UE_VERSION%\Engine\Binaries\Win64\UnrealEditor.exe" (
	set "UE_ROOT=%ProgramFiles%\Epic Games\UE_%UE_VERSION%"
)
if not defined UE_ROOT if exist "%ProgramFiles%\Epic Games\UE_%UE_VERSION%\Engine\Binaries\Win64\UnrealEditor-Win64-Shipping.exe" (
	set "UE_ROOT=%ProgramFiles%\Epic Games\UE_%UE_VERSION%"
)

:: Source-build hint: user can set UE_ROOT before running
if not defined UE_ROOT if defined UE58_ROOT if exist "%UE58_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" (
	set "UE_ROOT=%UE58_ROOT%"
)

if not defined UE_ROOT (
	echo.
	echo ERROR: Unreal Engine 5.8 is not installed ^(or not where this script can see it^).
	echo.
	echo Do this once:
	echo   1. Open the Epic Games Launcher
	echo   2. Unreal Engine  -^>  Library  -^>  Engine Versions  -^>  plus button
	echo   3. Install 5.8
	echo   4. Also install Visual Studio 2022 with the workload
	echo      "Game development with C++"
	echo   5. Double-click Setup.bat again
	echo.
	echo If 5.8 lives in a custom folder, run this in Command Prompt:
	echo   set UE58_ROOT=D:\Path\To\UE_5.8
	echo   Setup.bat
	echo.
	start "" "https://store.epicgames.com/en-US/download" >nul 2>&1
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
if exist "%ProgramFiles(x86)%\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe" (
	set "UVS=%ProgramFiles(x86)%\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe"
)
if not defined UVS if exist "!UE_ROOT!\Engine\Binaries\Win64\UnrealVersionSelector-Win64-Shipping.exe" (
	set "UVS=!UE_ROOT!\Engine\Binaries\Win64\UnrealVersionSelector-Win64-Shipping.exe"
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
