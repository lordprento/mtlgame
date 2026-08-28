@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

title MTL Game — install compile prereqs
echo.
echo Unreal failed with:
echo   Could not find NetFxSDK install dir
echo   Install a version of .NET Framework SDK at 4.6.0 or higher
echo.
echo That is NOT a bug in the game. SwarmInterface needs the
echo .NET Framework 4.8 Developer Pack / SDK.
echo.

set "INSTALLER=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\setup.exe"
if not exist "%INSTALLER%" set "INSTALLER=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vs_installer.exe"

set "VSINSTALL="
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if exist "%VSWHERE%" (
	for /f "usebackq tokens=*" %%I in (`"%VSWHERE%" -latest -products * -property installationPath 2^>nul`) do (
		set "VSINSTALL=%%I"
	)
)

echo [1/2] Opening the .NET Framework 4.8 Developer Pack download.
echo       Install it with the defaults. Restart if it asks.
echo.
start "" "https://dotnet.microsoft.com/en-us/download/dotnet-framework/net48"
echo       On that page click:  Developer Pack  ^(NDP48-DevPack-ENU.exe^)
echo.

if defined VSINSTALL if exist "%INSTALLER%" (
	echo [2/2] Also adding .NET 4.8 SDK components to:
	echo       !VSINSTALL!
	echo       Approve the Visual Studio Installer if it pops up.
	echo.
	"%INSTALLER%" modify --installPath "!VSINSTALL!" --add Microsoft.Net.Component.4.8.SDK --add Microsoft.Net.Component.4.8.TargetingPack --add Microsoft.Net.Component.4.6.2.TargetingPack --add Microsoft.Net.ComponentGroup.DevelopmentPrerequisites --passive --wait
) else (
	echo [2/2] Visual Studio Installer not found. The Developer Pack alone is enough.
)

echo.
echo When the .NET 4.8 Developer Pack install is DONE:
echo   1. Close Unreal if it is open
echo   2. Double-click Rebuild.bat
echo.
pause
endlocal
exit /b 0
