@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

title MTL Game — UE 5.8.2 rebuild
echo.
echo ============================================================
echo  MTL Game  ^|  Unreal Engine 5.8.2  ^|  manual C++ rebuild
echo ============================================================
echo.
echo  Unreal is asking for a rebuild because this is a C++ project
echo  with no precompiled Binaries. This script is that rebuild.
echo.

set "PROJECT=%cd%\mtlgame.uproject"
set "UE_ROOT="
set "EPIC_ROOT=%ProgramFiles%\Epic Games"
set "LAUNCHER_EXE=%EPIC_ROOT%\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe"

if not exist "%PROJECT%" (
	echo ERROR: mtlgame.uproject not found next to this script.
	pause
	exit /b 1
)

powershell -NoProfile -Command "if ($pwd.Path.Length -gt 48) { exit 1 }"
if errorlevel 1 (
	echo.
	echo ERROR: This folder path is too long for Unreal ^(Windows 260-char limit^).
	echo Do not compile from Downloads with the ZIP folder name.
	echo.
	echo Close Unreal, then either:
	echo   - Double-click Relocate.bat   ^(copies to C:\mtlgame^)
	echo   - Or copy this folder to C:\mtlgame yourself
	echo Then run Rebuild.bat from C:\mtlgame
	echo.
	pause
	exit /b 1
)

echo [1/4] Looking for Unreal Engine 5.8.2 ...
echo       Launcher: %EPIC_ROOT%\Launcher\Portal\Binaries\Win64
echo       Engine:   %EPIC_ROOT%\UE_5.8   ^(5.8.2 usually installs here^)
echo.

if defined UE58_ROOT call :TryRoot "%UE58_ROOT%"

if not defined UE_ROOT (
	for %%K in (
		"HKLM\SOFTWARE\EpicGames\Unreal Engine\5.8.2"
		"HKLM\SOFTWARE\EpicGames\Unreal Engine\5.8"
		"HKLM\SOFTWARE\WOW6432Node\EpicGames\Unreal Engine\5.8.2"
		"HKLM\SOFTWARE\WOW6432Node\EpicGames\Unreal Engine\5.8"
	) do (
		if not defined UE_ROOT (
			for /f "tokens=2*" %%A in ('reg query %%K /v InstalledDirectory 2^>nul') do (
				call :TryRoot "%%B"
			)
		)
	)
)

if not defined UE_ROOT call :TryRoot "%EPIC_ROOT%\UE_5.8.2"
if not defined UE_ROOT call :TryRoot "%EPIC_ROOT%\UE_5.8"

if not defined UE_ROOT (
	echo ERROR: Unreal Engine 5.8.2 was not found on disk.
	echo Install 5.8 from the Epic Launcher, wait until it finishes, then run this again.
	if exist "%LAUNCHER_EXE%" start "" "%LAUNCHER_EXE%"
	pause
	exit /b 1
)

echo       Found: !UE_ROOT!
echo.

echo [1b] Checking .NET Framework SDK ^(NetFxSDK^) ...
set "HAS_NETFX="
for %%K in (
	"HKLM\SOFTWARE\WOW6432Node\Microsoft\Microsoft SDKs\NETFXSDK\4.8"
	"HKLM\SOFTWARE\Microsoft\Microsoft SDKs\NETFXSDK\4.8"
	"HKLM\SOFTWARE\WOW6432Node\Microsoft\Microsoft SDKs\NETFXSDK\4.6.2"
	"HKLM\SOFTWARE\Microsoft\Microsoft SDKs\NETFXSDK\4.6.2"
) do (
	reg query %%K /v KitsInstallationFolder >nul 2>&1 && set "HAS_NETFX=1"
)
if not defined HAS_NETFX (
	echo.
	echo ERROR: .NET Framework SDK 4.6+ is missing. Unreal cannot compile without it.
	echo This is the SwarmInterface / NetFxSDK error.
	echo.
	echo Run InstallPrereqs.bat  ^(installs the 4.8 Developer Pack^)
	echo then run Rebuild.bat again.
	echo.
	pause
	exit /b 1
)
echo       NetFxSDK found.
echo.

if exist "%cd%\Intermediate" (
	findstr /s /m /i /c:"Downloads" "%cd%\Intermediate\*" >nul 2>&1
	if not errorlevel 1 (
		echo Stale Intermediate cache still points at Downloads. Deleting it...
		rmdir /s /q "%cd%\Intermediate"
	)
)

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
	echo WARNING: Visual Studio 2022 C++ tools were not found.
	echo The rebuild WILL fail without them.
	echo Install Visual Studio 2022 with workload "Game development with C++"
	echo https://visualstudio.microsoft.com/vs/community/
	echo.
	echo Press any key to try anyway, or close this window first.
	pause
)

echo.
echo [3/4] Generating Visual Studio project files ...
echo       CLOSE Unreal Editor if it is still open.
echo.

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
	echo ERROR: Generating project files failed.
	pause
	exit /b 1
)

echo.
echo [4/4] Compiling MtlGameEditor Win64 Development against 5.8.2 ...
echo       First compile: 10-30 minutes. Leave this window open.
echo.

call "!UE_ROOT!\Engine\Build\BatchFiles\Build.bat" MtlGameEditor Win64 Development -Project="%PROJECT%" -WaitMutex -FromMsBuild
if errorlevel 1 (
	echo.
	echo ERROR: Manual rebuild failed. Real Unreal log ^(last 60 lines^):
	echo ------------------------------------------------------------
	powershell -NoProfile -Command "Get-Content -LiteralPath $env:LOCALAPPDATA\UnrealBuildTool\Log.txt -Tail 60"
	echo ------------------------------------------------------------
	echo.
	echo If you see 'longer than 260 characters': copy the project to C:\mtlgame first.
	echo If you see NetFxSDK: run InstallPrereqs.bat
	echo If you see Windows SDK: install Windows 10/11 SDK in Visual Studio Installer.
	echo.
	if not exist "%cd%\Saved" mkdir "%cd%\Saved"
	copy /Y "%LOCALAPPDATA%\UnrealBuildTool\Log.txt" "%cd%\Saved\UBTLog.txt" >nul
	echo Full log copied to Saved\UBTLog.txt
	pause
	exit /b 1
)

echo.
echo Rebuild succeeded. Binaries are in this project's Binaries\Win64 folder.
echo.

if /i "%MTL_SKIP_EDITOR%"=="1" (
	echo Now double-click mtlgame.uproject  —  it should open without asking to rebuild.
	pause
	endlocal
	exit /b 0
)

echo Opening Unreal Editor 5.8.2 with this project ...
if exist "!UE_ROOT!\Engine\Binaries\Win64\UnrealEditor.exe" (
	start "" "!UE_ROOT!\Engine\Binaries\Win64\UnrealEditor.exe" "%PROJECT%"
) else (
	start "" "!UE_ROOT!\Engine\Binaries\Win64\UnrealEditor-Win64-Shipping.exe" "%PROJECT%"
)

endlocal
exit /b 0

:TryRoot
if defined UE_ROOT goto :eof
if exist "%~1\Engine\Binaries\Win64\UnrealEditor.exe" set "UE_ROOT=%~1"
if not defined UE_ROOT if exist "%~1\Engine\Binaries\Win64\UnrealEditor-Win64-Shipping.exe" set "UE_ROOT=%~1"
goto :eof
