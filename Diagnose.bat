@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title MTL Game — diagnose compile
echo.
echo Folder: %cd%
powershell -NoProfile -Command "Write-Host ('Path length: ' + $pwd.Path.Length)"
if exist "%cd%\mtlgame.uproject" (echo uproject: YES) else (echo uproject: MISSING)

echo.
echo Windows SDK:
if exist "C:\Program Files (x86)\Windows Kits\10\Include" (
	dir /b /ad "C:\Program Files (x86)\Windows Kits\10\Include"
) else (
	echo   NOT FOUND
)

echo.
echo Last 80 lines of UnrealBuildTool log:
echo ------------------------------------------------------------
powershell -NoProfile -Command "Get-Content -LiteralPath $env:LOCALAPPDATA\UnrealBuildTool\Log.txt -Tail 80"
echo ------------------------------------------------------------
echo.
echo Copy everything above and send it back.
pause
endlocal
