@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title MTL Game — move to a short path
echo.
echo Unreal failed because this folder path is too long ^(over 260 characters^).
echo Windows cannot compile UE projects from a deep Downloads ZIP path.
echo.
echo This will copy the project to:  C:\mtlgame
echo Then you run Rebuild.bat from there.
echo.
echo Close Unreal Editor first.
pause

set "DEST=C:\mtlgame"
if not exist "%DEST%" mkdir "%DEST%"

echo Copying to %DEST% ...
robocopy "%~dp0." "%DEST%" /E /XD Intermediate Binaries DerivedDataCache Saved .git /NFL /NDL /NJH /NJS
if %ERRORLEVEL% GEQ 8 (
	echo Copy failed. Try running this window as Administrator.
	pause
	exit /b 1
)

echo.
echo Done. Opening C:\mtlgame
echo Double-click Rebuild.bat in that folder next.
echo.
explorer "%DEST%"
endlocal
exit /b 0
