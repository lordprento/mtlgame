@echo off
cd /d "%~dp0"
echo Deleting stale Intermediate / Binaries / Saved so Unreal stops using the Downloads path...
if exist Intermediate rmdir /s /q Intermediate
if exist Binaries rmdir /s /q Binaries
if exist Saved rmdir /s /q Saved
if exist .vs rmdir /s /q .vs
del /q *.sln 2>nul
del /q *.vcxproj 2>nul
del /q *.vcxproj.filters 2>nul
echo Done. Run Rebuild.bat next.
pause
